from pydantic import BaseModel, Field
from typing import Literal

class UserStory(BaseModel):
    """ A single user story derived from requirements. """
    id: str = Field(description='Short unique identfier e.g. "PDS-001"')
    title: str = Field(description='One-line summary of the story')
    as_a: str = Field(description='The user role eg. "registered customer" ')
    i_want: str = Field(description='The capabitiy the user wants.')
    so_that: str = Field(description='The business value or reason')
    acceptance_criteria: list[str] = Field(description='list of testable conditions that define "done" for this story')
    priority: Literal['high','medium','low'] = Field(description='Relative priority of this story')


class UserStoriesOutput(BaseModel):
    """ The full structure output of Agent 1. """
    stories: list[UserStory] = Field(description='All user stories derived from the input requirements')
    accemptions: list[str] = Field(default_factory=list,description='Any assumptions the agent made due to ambigious requirements')