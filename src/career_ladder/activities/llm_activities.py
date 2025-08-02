from litellm import acompletion
from temporalio import activity

from career_ladder.logging_config import get_logger
from career_ladder.models import GuessInput, GuessResult

logger = get_logger(__name__)


@activity.defn
async def evaluate_guess(target_role: str, guess_input: GuessInput, attempts: int) -> GuessResult:
    """Evaluate if the guess matches the target role using Gemini LLM with guardrails."""
    activity_info = activity.info()
    logger.info(
        "evaluating_guess",
        workflow_id=activity_info.workflow_id,
        activity_id=activity_info.activity_id,
        guess=guess_input.guess,
        target_role=target_role,
    )

    # Check for exact match first
    is_correct = guess_input.guess.lower().strip() == target_role.lower().strip()

    if is_correct:
        logger.info(
            "guess_correct",
            workflow_id=activity_info.workflow_id,
            guess=guess_input.guess,
            target_role=target_role,
        )
        return GuessResult(
            correct=True,
            feedback=f"🎉 Correct! The target role was '{target_role}'.",
            attempts_remaining=-1,
        )

    # Use LLM to generate contextual feedback
    prompt = f"""You are helping someone guess a job title.
The target job title is: "{target_role}"
Their guess was: "{guess_input.guess}"

Provide helpful feedback without revealing the answer. Consider:
- How close their guess is semantically
- If they're in the right industry/domain
- If the seniority level is similar
- Any words that might be partially correct

Keep feedback encouraging and under 50 words. Don't reveal the answer."""

    try:
        logger.info(
            "calling_llm_for_feedback",
            workflow_id=activity_info.workflow_id,
            model="gemini/gemini-1.5-flash",
        )
        response = await acompletion(
            model="gemini/gemini-1.5-flash",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=100,
        )

        feedback = response.choices[0].message.content.strip()
        logger.info(
            "llm_feedback_generated",
            workflow_id=activity_info.workflow_id,
            feedback_length=len(feedback),
        )
    except Exception as e:
        logger.error(
            "llm_error",
            workflow_id=activity_info.workflow_id,
            error=str(e),
            exc_info=True,
        )
        # Fallback to simple feedback
        feedback = "Keep trying! Think about different tech roles."

    return GuessResult(correct=False, feedback=feedback, attempts_remaining=-1)


@activity.defn
async def generate_hint(target_role: str, attempt_number: int) -> str:
    """Generate a hint about the target role using Gemini."""
    activity_info = activity.info()
    logger.info(
        "generating_hint",
        workflow_id=activity_info.workflow_id,
        activity_id=activity_info.activity_id,
        target_role=target_role,
        attempt_number=attempt_number,
    )

    difficulty_level = ["very subtle", "subtle", "moderate", "helpful", "very helpful"]
    level = min(attempt_number, len(difficulty_level) - 1)

    prompt = f"""Generate a {difficulty_level[level]} hint for someone trying to guess the job title: "{target_role}"

Rules:
- Don't reveal the exact title
- Make the hint progressively more helpful based on the difficulty level
- Keep it under 30 words
- Focus on responsibilities, skills, or industry context"""

    try:
        logger.info(
            "calling_llm_for_hint",
            workflow_id=activity_info.workflow_id,
            model="gemini/gemini-1.5-flash",
            difficulty=difficulty_level[level],
        )
        response = await acompletion(
            model="gemini/gemini-1.5-flash",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=50,
        )

        hint = response.choices[0].message.content.strip()
        logger.info(
            "llm_hint_generated",
            workflow_id=activity_info.workflow_id,
            hint_length=len(hint),
        )
    except Exception as e:
        logger.error(
            "llm_hint_error",
            workflow_id=activity_info.workflow_id,
            error=str(e),
            exc_info=True,
        )
        # Fallback hints
        hints = [
            f"It's a {len(target_role.split())} word job title",
            f"The first letter is '{target_role[0]}'",
            f"It contains {len(target_role)} characters total",
        ]
        hint = hints[min(attempt_number, len(hints) - 1)]

    return f"💡 Hint: {hint}"
