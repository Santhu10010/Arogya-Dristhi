"""Screening next steps for adults using published U.S. guidance."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DIABETES_SCREENING = (
    "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/"
    "screening-for-prediabetes-and-type-2-diabetes"
)
DIABETES_TESTING = "https://www.cdc.gov/diabetes/diabetes-testing/"
BP_SCREENING = (
    "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/"
    "hypertension-in-adults-screening"
)
BP_HOME = (
    "https://www.heart.org/en/health-topics/high-blood-pressure/"
    "understanding-blood-pressure-readings/monitoring-your-blood-pressure-at-home/"
)
BP_LOW = (
    "https://www.heart.org/en/health-topics/high-blood-pressure/"
    "the-facts-about-high-blood-pressure/low-blood-pressure-when-blood-pressure-is-too-low"
)
SLEEP_SYMPTOMS = "https://www.nhlbi.nih.gov/health/sleep-apnea/symptoms"
FIRST_AID = "https://cpr.heart.org/en/resuscitation-science/2024-first-aid-guidelines/"

Priority = Literal["routine", "appointment", "prompt", "recheck_now", "contact_now", "emergency"]
PRIORITIES = ("routine", "appointment", "prompt", "recheck_now", "contact_now", "emergency")


class GuidanceInputs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    adult_scope_confirmed: Literal[True]
    emergency_symptoms: bool = False
    age: int | None = Field(default=None, ge=18, le=120)
    bmi: float | None = Field(default=None, ge=8, le=120, allow_inf_nan=False)
    diabetes_symptoms: bool = False
    diabetes_family_history: bool = False
    known_diabetes: bool = False
    systolic: int | None = Field(default=None, ge=30, le=400)
    diastolic: int | None = Field(default=None, ge=15, le=300)
    repeat_very_high_reading: bool = False
    sleep_symptoms: bool = False

    @model_validator(mode="after")
    def check_reading(self):
        if (self.systolic is None) != (self.diastolic is None):
            raise ValueError("Enter both blood pressure numbers or leave both blank.")
        if self.systolic is not None and self.diastolic is not None:
            if self.systolic <= self.diastolic:
                raise ValueError("The upper blood pressure number must exceed the lower number.")
        return self


class Action(BaseModel):
    priority: Priority
    title: str
    detail: str
    source_url: str | None = None


def diabetes_action(values: GuidanceInputs) -> Action:
    if values.diabetes_symptoms:
        return Action(
            priority="prompt",
            title="Contact a clinician promptly about these symptoms",
            detail="Tell them about symptoms such as frequent urination, unusual thirst, or unexplained weight loss.",
            source_url=DIABETES_TESTING,
        )
    if values.known_diabetes:
        return Action(
            priority="routine",
            title="Follow your existing diabetes care plan",
            detail="Ask your care team when your next diabetes check is due.",
            source_url=DIABETES_TESTING,
        )
    meets_screening_criteria = (
        values.age is not None and 35 <= values.age <= 70
        and values.bmi is not None and values.bmi >= 25
    )
    if meets_screening_criteria or values.diabetes_family_history:
        return Action(
            priority="appointment",
            title="Discuss diabetes screening with a clinician",
            detail="Ask whether a blood sugar or A1C test is appropriate and when to have it.",
            source_url=DIABETES_SCREENING,
        )
    return Action(
        priority="routine",
        title="Ask when diabetes screening is due",
        detail="At a routine visit, ask about timing based on your age, prior testing and other risk factors.",
        source_url=DIABETES_SCREENING,
    )


def blood_pressure_action(values: GuidanceInputs) -> Action:
    upper, lower = values.systolic, values.diastolic
    if upper is None or lower is None:
        return Action(
            priority="routine",
            title="Arrange a blood pressure check",
            detail="Use a validated upper-arm monitor or get a measurement from a healthcare professional.",
            source_url=BP_SCREENING,
        )
    if upper > 180 or lower > 120:
        if values.repeat_very_high_reading:
            return Action(
                priority="contact_now",
                title="Contact a healthcare professional immediately",
                detail="The repeat reading is still very high. Share both readings with the clinician.",
                source_url=BP_HOME,
            )
        return Action(
            priority="recheck_now",
            title="Repeat the very high reading after at least one minute",
            detail="If the upper number is still above 180 or the lower number above 120, contact a healthcare professional immediately.",
            source_url=BP_HOME,
        )
    if upper >= 130 or lower >= 80:
        return Action(
            priority="appointment",
            title="Record repeat readings and arrange a review",
            detail="Share the readings with a clinician. A series of properly taken readings provides more information than one measurement.",
            source_url=BP_HOME,
        )
    if upper < 90 or lower < 60:
        return Action(
            priority="routine",
            title="Recheck the low reading",
            detail="Share repeated low readings with a clinician, especially if you feel dizzy or weak.",
            source_url=BP_LOW,
        )
    return Action(
        priority="routine",
        title="Continue routine blood pressure checks",
        detail="Keep a record of your measurements and follow the schedule your clinician recommends.",
        source_url=BP_SCREENING,
    )


def sleep_action(values: GuidanceInputs) -> Action:
    if values.sleep_symptoms:
        return Action(
            priority="appointment",
            title="Discuss sleep symptoms with a clinician",
            detail="Mention frequent loud snoring, gasping, breathing pauses, or excessive daytime sleepiness. Ask whether a sleep evaluation is appropriate.",
            source_url=SLEEP_SYMPTOMS,
        )
    return Action(
        priority="routine",
        title="Bring up persistent sleep concerns at a routine visit",
        detail="Pay attention to recurring sleepiness or breathing changes reported by someone who observes you sleeping.",
        source_url=SLEEP_SYMPTOMS,
    )


def recommend(values: GuidanceInputs) -> dict:
    items = [
        {"key": key, "condition": condition, **action.model_dump()}
        for key, condition, action in (
            ("diabetes", "Diabetes", diabetes_action(values)),
            ("blood_pressure", "Blood pressure", blood_pressure_action(values)),
            ("sleep_apnea", "Sleep apnea", sleep_action(values)),
        )
    ]
    if values.emergency_symptoms:
        emergency = Action(
            priority="emergency",
            title="Call local emergency services now",
            detail="Get emergency help for the warning signs you reported. Keep the routine screening steps for later.",
            source_url=FIRST_AID,
        )
        combined = {"key": "combined", "condition": "Combined", **emergency.model_dump()}
    else:
        # Keep the complete set of actions and summarize only the highest priority.
        lead = max(items, key=lambda item: PRIORITIES.index(item["priority"]))
        combined = {
            "key": "combined",
            "condition": "Combined",
            "priority": lead["priority"],
            "title": lead["title"] if lead["priority"] != "routine" else "Continue routine checks",
            "detail": (
                f'The highest-priority step is under {lead["condition"]}. Review all three results below.'
                if lead["priority"] != "routine" else "Review all three results for any checks or follow-up to plan."
            ),
            "source_url": lead["source_url"] if lead["priority"] != "routine" else None,
        }
    return {"combined": combined, "items": items}
