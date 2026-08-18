from pydantic import BaseModel, Field

class DataEntry(BaseModel):
    """A single data entry/table in the technical design. """
    name: str = Field(description="Entity name e.g. 'Task', 'User' ")
    fields: str = Field(description="List of field descreptions e.g. 'id: UUID Primary key'")
    relationship: list[str] = Field(default_factory=list,description="Relationships to other entities e.g. 'belongs to User' ")

class ApiEndPoint(BaseModel):
    """A single API Endpoint in the technical design. """
    method: str = Field(description="HTTP metonds e.g. 'POST', 'GET' ")
    path: str = Field(description="URL Path e.g. /task/{task_id} ")
    descreption: str = Field(description="What this endpoint does.")
    linked_story_ids: list[str] = Field(default_factory=list,description="IDs of user stories their endpoint fulfills e.g. ['add_task'] ")

class DesignDocOutput(BaseModel):
    """The full structured output of Agent 2. """
    functional_overview: str = Field(description="Plain-language summary of what system does, that derived from the approved user stories")
    architecher_summary: str = Field(description="High level Technical approch like e.g. Rest APi with, FastAPI backend, Postgre SQL Database")
    data_model: list[DataEntry] = Field(description="ALL Data Entries needed to support the user stories.")
    api_endpoints: list[ApiEndPoint] = Field(description="ALL API endpoints needed to support the user stories.")
    open_questions: list[str] = Field(default_factory=list, description="Technical ambiguities or decisions that need human input.")
