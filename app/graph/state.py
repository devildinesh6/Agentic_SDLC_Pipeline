from typing import TypedDict, Literal, Optional
from app.schemas.user_stories import UserStoriesOutput
from app.schemas.design_doc import DesignDocOutput
from app.schemas.generated_code import GeneratedCodeOutput
from app.schemas.test_cases import TestCasesOutput
from app.schemas.test_report import TestReportOutput

ReviewStatus = Literal["pending","approved","edited","rejected"]

class PipelineState(TypedDict):

    raw_requirements: str

    user_stories: Optional[UserStoriesOutput]
    user_stories_review_status: ReviewStatus

    design_doc: Optional[DesignDocOutput]
    design_doc_review_status: ReviewStatus

    generated_code: Optional[GeneratedCodeOutput]
    generated_code_review_status: ReviewStatus
    sandbox_result: Optional[dict]

    test_cases: Optional[TestCasesOutput]
    test_cases_review_status: ReviewStatus
    test_run_result: Optional[dict]

    test_report: Optional[TestReportOutput]
    test_report_review_status: ReviewStatus

    human_feedback: Optional[str]
