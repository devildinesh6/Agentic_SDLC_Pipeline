import io
import tarfile
import time
import docker
import ast
import re
import sys
from docker.errors import ContainerError, ImageNotFound, APIError, NotFound
from requests.exceptions import ReadTimeout

from app.schemas.generated_code import GeneratedCodeOutput
from app.schemas.test_cases import TestCasesOutput

SANDBOX_IMAGE = 'sdlc-sandbox:latest'
CONTAINER_WORKDIR = "/sandbox"
TIMEOUT_SECONDS = 30
STDLIB_MODULES = set(sys.stdlib_module_names)
IMAGE_CHECK_RETRIES = 3
IMAGE_CHECK_RETRY_DELAY = 0.5

# Import names whose pip package name doesn't match (pip install <import_name>
# would install the wrong package, or one that doesn't exist).
IMPORT_TO_PACKAGE = {
    "jwt": "PyJWT",
    "yaml": "PyYAML",
    "cv2": "opencv-python",
    "PIL": "Pillow",
}


def _get_sandbox_image(client):
    """
    Looks up the sandbox image, retrying briefly to absorb Docker's
    image-store index lag right after a build (bare-name lookups can
    transiently 404 for ~1s even though the image exists).
    """
    last_error = None
    for attempt in range(IMAGE_CHECK_RETRIES):
        try:
            return client.images.get(SANDBOX_IMAGE)
        except ImageNotFound as e:
            last_error = e
            if attempt < IMAGE_CHECK_RETRIES - 1:
                time.sleep(IMAGE_CHECK_RETRY_DELAY)
    raise last_error # type: ignore


def _safe_remove_container(container):
    """Removes a container, tolerating one that's already gone."""
    try:
        container.remove(force=True)
    except (NotFound, APIError):
        pass


def _build_tar_achive(code: GeneratedCodeOutput) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for file in code.files:
            file_bytes = file.content.encode("utf-8")
            info = tarfile.TarInfo(name=file.filename)
            info.size = len(file_bytes)
            tar.addfile(info, io.BytesIO(file_bytes))
    buffer.seek(0)
    return buffer.read()


def detect_dependencies(files, local_module_names: set[str]) -> list[str]:
    """
    Scans generated file contents for top-level imports, excluding Python's
    own standard library and the app's own generated files. Whatever remains
    must be a real pip package — this generalizes better than a curated
    whitelist, which will always miss something the LLM imports.
    """
    found = set()
    import_pattern = re.compile(r"^\s*(?:from|import)\s+([a-zA-Z0-9_]+)", re.MULTILINE)

    for f in files:
        for match in import_pattern.finditer(f.content):
            module = match.group(1)
            if module in STDLIB_MODULES:
                continue
            if module in local_module_names:
                continue
            found.add(IMPORT_TO_PACKAGE.get(module, module))

    return list(found)

def validate_python_syntax(files) -> list[str]:
    """
    Checks each file's content for valid Python syntax using ast.parse.
    Returns a list of error messages (empty list = all files valid).
    """
    errors = []
    for f in files:
        try:
            ast.parse(f.content, filename=f.filename)
        except SyntaxError as e:
            errors.append(f"{f.filename}: {e}")
    return errors

def run_generated_code(code: GeneratedCodeOutput) -> dict:
    """
    Runs the given generated code inside a disposable, network-isolated
    Docker container. Installs any listed dependencies first.
    Returns a dict describing what happened.
    """
    client = docker.from_env()

    try:
        _get_sandbox_image(client)
    except ImageNotFound:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Sandbox image '{SANDBOX_IMAGE}' not found. "
                      f"Build it first with: docker build -t {SANDBOX_IMAGE} "
                      f"-f app/sandbox/Dockerfile.sandbox app/sandbox",
            "exit_code": None,
        }

    # Defensive cleanup: strip any accidental "python"/"python3" prefix
    # the LLM might mistakenly include in the entry_point field.
    entry_point = code.entry_point.strip()
    for prefix in ("python3 ", "python "):
        if entry_point.startswith(prefix):
            entry_point = entry_point[len(prefix):]
            break

    filenames = [f.filename for f in code.files]
    if entry_point not in filenames:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"entry_point '{entry_point}' does not match any "
                      f"generated file. Available files: {filenames}",
            "exit_code": None,
        }
    
    local_names = {f.filename.rsplit(".", 1)[0] for f in code.files}
    detected = detect_dependencies(code.files, local_names)
    all_deps = list(set(code.dependencies + detected))

    if all_deps:
        deps = " ".join(all_deps)
        full_command = f"pip install --quiet {deps} && python3 {entry_point}"
    else:
        full_command = f"python3 {entry_point}"

    container = client.containers.create(
        image=SANDBOX_IMAGE,
        command=["sh", "-c", full_command],
        working_dir=CONTAINER_WORKDIR,
        network_disabled=False,
        mem_limit="256m",
        nano_cpus=int(0.5 * 1e9),
        detach=True,
    )

    try:
        tar_bytes = _build_tar_achive(code)
        container.put_archive(CONTAINER_WORKDIR, tar_bytes)

        container.start()
        try:
            exit_result = container.wait(timeout=TIMEOUT_SECONDS)
        except (ReadTimeout, APIError) as e:
            container.stop()
            container.remove(force=True)
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Sandbox execution timed out waiting for the container: {e}",
                "exit_code": None,
            }
        exit_code = exit_result.get("StatusCode")

        stdout = container.logs(stdout=True, stderr=False).decode("utf-8", errors="replace")
        stderr = container.logs(stdout=False, stderr=True).decode("utf-8", errors="replace")

        return {
            "success": exit_code == 0,
            "stdout": stdout,
            "stderr": stderr,
            "exit_code": exit_code,
        }

    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Sandbox execution failed: {e}",
            "exit_code": None,
        }

    # finally:
    #     container.remove(force=True)


def run_tests_in_sandbox(code: GeneratedCodeOutput, tests: TestCasesOutput) -> dict:
    """
    Runs the given test files against the given application code inside a
    disposable, network-isolated Docker container. Returns a dict describing
    what happened, including pytest's own output.
    """
    client = docker.from_env()

    try:
        _get_sandbox_image(client)
    except ImageNotFound:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Sandbox image '{SANDBOX_IMAGE}' not found. "
                      f"Build it first with: docker build -t {SANDBOX_IMAGE} "
                      f"-f app/sandbox/Dockerfile.sandbox app/sandbox",
            "exit_code": None,
        }

    local_names = {f.filename.rsplit(".", 1)[0] for f in code.files}
    detected = detect_dependencies(code.files, local_names) + detect_dependencies(tests.test_files, local_names)
    # httpx2 is required by starlette's TestClient (used by fastapi.testclient)
    # but is never directly imported by generated test files, so the static
    # detect_dependencies() scan above can't see it — always install it
    # alongside pytest so FastAPI TestClient-based tests don't crash on import.
    all_deps = list(set(code.dependencies + tests.test_dependencies + detected + ["pytest", "httpx2"]))
    deps = " ".join(all_deps)

    full_command = (
        f"pip install --quiet {deps} && "
        f"python3 -m pytest -v --tb=short 2>&1"
    )

    container = client.containers.create(
        image=SANDBOX_IMAGE,
        command=["sh", "-c", full_command],
        working_dir=CONTAINER_WORKDIR,
        network_disabled=False,
        mem_limit="256m",
        nano_cpus=int(0.5 * 1e9),
        detach=True,
    )

    try:
        # Combine app files and test files into one archive — tests need
        # the app code alongside them to import from.
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w") as tar:
            for file in code.files:
                file_bytes = file.content.encode("utf-8")
                info = tarfile.TarInfo(name=file.filename)
                info.size = len(file_bytes)
                tar.addfile(info, io.BytesIO(file_bytes))
            for test_file in tests.test_files:
                file_bytes = test_file.content.encode("utf-8")
                info = tarfile.TarInfo(name=test_file.filename)
                info.size = len(file_bytes)
                tar.addfile(info, io.BytesIO(file_bytes))
        buffer.seek(0)
        tar_bytes = buffer.read()

        container.put_archive(CONTAINER_WORKDIR, tar_bytes)

        container.start()
        # Testing can take longer than a single script run — give it more room.
        try:
            exit_result = container.wait(timeout=60)
        except (ReadTimeout, APIError) as e:
            container.stop()
            container.remove(force=True)
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Sandbox test execution timed out waiting for the container: {e}",
                "exit_code": None,
            }
        exit_code = exit_result.get("StatusCode")

        # pytest output is redirected to stdout via 2>&1 in the command above.
        stdout = container.logs(stdout=True, stderr=False).decode("utf-8", errors="replace")

        return {
            "success": exit_code == 0,
            "stdout": stdout,
            "stderr": "",
            "exit_code": exit_code,
        }

    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Sandbox test execution failed: {e}",
            "exit_code": None,
        }

    finally:
        _safe_remove_container(container)


