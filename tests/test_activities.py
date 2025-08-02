from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from career_ladder.activities.llm_activities import evaluate_guess, generate_hint
from career_ladder.models import GuessInput


# Create a mock activity info
def create_mock_activity_info() -> MagicMock:
    mock_info = MagicMock()
    mock_info.workflow_id = "test-workflow-123"
    mock_info.activity_id = "test-activity-456"
    return mock_info


@pytest.mark.asyncio
async def test_evaluate_guess_correct() -> None:
    """Test that exact matches are detected as correct."""
    with patch(
        "career_ladder.activities.llm_activities.activity.info",
        return_value=create_mock_activity_info(),
    ):
        result = await evaluate_guess(
            target_role="Software Engineer",
            guess_input=GuessInput(guess="software engineer"),
            attempts=-1,
        )

        assert result.correct is True
        assert "Correct!" in result.feedback
        assert "Software Engineer" in result.feedback


@pytest.mark.asyncio
async def test_evaluate_guess_incorrect_with_llm() -> None:
    """Test incorrect guess with LLM feedback."""
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[
        0
    ].message.content = "You're close! Think about backend development roles."

    with (
        patch(
            "career_ladder.activities.llm_activities.activity.info",
            return_value=create_mock_activity_info(),
        ),
        patch(
            "career_ladder.activities.llm_activities.acompletion", new_callable=AsyncMock
        ) as mock_acompletion,
    ):
        mock_acompletion.return_value = mock_response

        result = await evaluate_guess(
            target_role="Backend Developer",
            guess_input=GuessInput(guess="Frontend Developer"),
            attempts=-1,
        )

        assert result.correct is False
        assert "backend development" in result.feedback.lower()
        mock_acompletion.assert_called_once()


@pytest.mark.asyncio
async def test_evaluate_guess_llm_error_fallback() -> None:
    """Test fallback when LLM fails."""
    with (
        patch(
            "career_ladder.activities.llm_activities.activity.info",
            return_value=create_mock_activity_info(),
        ),
        patch(
            "career_ladder.activities.llm_activities.acompletion", new_callable=AsyncMock
        ) as mock_acompletion,
    ):
        mock_acompletion.side_effect = Exception("API Error")

        result = await evaluate_guess(
            target_role="Data Scientist", guess_input=GuessInput(guess="Data Analyst"), attempts=-1
        )

        assert result.correct is False
        assert result.feedback == "Keep trying! Think about different tech roles."


@pytest.mark.asyncio
async def test_generate_hint_with_llm() -> None:
    """Test hint generation with LLM."""
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[0].message.content = "This role involves managing cloud infrastructure."

    with (
        patch(
            "career_ladder.activities.llm_activities.activity.info",
            return_value=create_mock_activity_info(),
        ),
        patch(
            "career_ladder.activities.llm_activities.acompletion", new_callable=AsyncMock
        ) as mock_acompletion,
    ):
        mock_acompletion.return_value = mock_response

        hint = await generate_hint("DevOps Engineer", 0)

        assert "💡 Hint:" in hint
        assert "cloud infrastructure" in hint
        mock_acompletion.assert_called_once()


@pytest.mark.asyncio
async def test_generate_hint_llm_error_fallback() -> None:
    """Test hint generation fallback when LLM fails."""
    with (
        patch(
            "career_ladder.activities.llm_activities.activity.info",
            return_value=create_mock_activity_info(),
        ),
        patch(
            "career_ladder.activities.llm_activities.acompletion", new_callable=AsyncMock
        ) as mock_acompletion,
    ):
        mock_acompletion.side_effect = Exception("API Error")
        hint = await generate_hint("Product Manager", 0)

        assert "💡 Hint:" in hint
        assert "2 word job title" in hint  # Fallback hint


@pytest.mark.asyncio
async def test_generate_hint_progressive_difficulty() -> None:
    """Test that hints get progressively more helpful."""
    mock_responses = [
        "This role is in the technology sector.",
        "It involves writing and deploying applications.",
        "They work closely with product teams to build features.",
        "This person writes code for web and mobile apps.",
        "They are responsible for the implementation of software solutions.",
    ]

    for i, expected_content in enumerate(mock_responses):
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = expected_content

        with (
            patch(
                "career_ladder.activities.llm_activities.activity.info",
                return_value=create_mock_activity_info(),
            ),
            patch(
                "career_ladder.activities.llm_activities.acompletion", new_callable=AsyncMock
            ) as mock_acompletion,
        ):
            mock_acompletion.return_value = mock_response

            hint = await generate_hint("Software Developer", i)

            assert "💡 Hint:" in hint
            assert expected_content in hint


@pytest.mark.asyncio
async def test_evaluate_guess_case_insensitive() -> None:
    """Test that guesses are case insensitive."""
    test_cases = [
        ("DATA SCIENTIST", "data scientist"),
        ("Data Scientist", "DATA SCIENTIST"),
        ("dAtA sCiEnTiSt", "DaTa ScIeNtIsT"),
    ]

    with (
        patch(
            "career_ladder.activities.llm_activities.activity.info",
            return_value=create_mock_activity_info(),
        ),
    ):
        for target, guess in test_cases:
            result = await evaluate_guess(
                target_role=target, guess_input=GuessInput(guess=guess), attempts=-1
            )
            assert result.correct is True


@pytest.mark.asyncio
async def test_evaluate_guess_whitespace_handling() -> None:
    """Test that extra whitespace is handled correctly."""
    with patch(
        "career_ladder.activities.llm_activities.activity.info",
        return_value=create_mock_activity_info(),
    ):
        result = await evaluate_guess(
            target_role="Software Engineer",
            guess_input=GuessInput(guess="  software engineer  "),
            attempts=-1,
        )
        assert result.correct is True
