from pydantic import BaseModel


class GuessInput(BaseModel):
    guess: str


class GuessResult(BaseModel):
    correct: bool
    feedback: str
    attempts_remaining: int
