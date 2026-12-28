"""
TCK-20260824-LIFE-STAGE-TRANSITIONS: pure-function coverage for stage_for() and
LifeStageService.is_forward_transition().
"""
from src.ai.life_stage import LifeStageService
from src.core.life_span import LifeStages, stage_for
from src.core.state import LifeStage


def test_stage_for_changes_exactly_at_the_declared_ages():
    stages = LifeStages(adult_ticks=10, old_ticks=20, death_ticks=30)
    assert stage_for(0, stages) == LifeStage.CHILD
    assert stage_for(stages.adult_ticks - 1, stages) == LifeStage.CHILD
    assert stage_for(stages.adult_ticks, stages) == LifeStage.ADULT
    assert stage_for(stages.old_ticks - 1, stages) == LifeStage.ADULT
    assert stage_for(stages.old_ticks, stages) == LifeStage.ELDER
    assert stage_for(stages.death_ticks, stages) == LifeStage.ELDER


def test_is_forward_transition_promotes_only_forward():
    assert LifeStageService.is_forward_transition(LifeStage.CHILD, LifeStage.ADULT) is True
    assert LifeStageService.is_forward_transition(LifeStage.ADULT, LifeStage.ELDER) is True
    assert LifeStageService.is_forward_transition(LifeStage.CHILD, LifeStage.ELDER) is True


def test_is_forward_transition_rejects_same_or_backward():
    assert LifeStageService.is_forward_transition(LifeStage.ADULT, LifeStage.ADULT) is False
    assert LifeStageService.is_forward_transition(LifeStage.ELDER, LifeStage.ADULT) is False
    assert LifeStageService.is_forward_transition(LifeStage.ELDER, LifeStage.CHILD) is False
    assert LifeStageService.is_forward_transition(LifeStage.ADULT, LifeStage.CHILD) is False


def test_is_forward_transition_elder_never_regresses_from_recomputed_lower_candidate():
    """An already-ELDER entity fed a re-computed CHILD or ADULT candidate must NOT regress --
    the forward-only monotonicity guard this ticket's trigger depends on."""
    assert LifeStageService.is_forward_transition(LifeStage.ELDER, LifeStage.CHILD) is False
    assert LifeStageService.is_forward_transition(LifeStage.ELDER, LifeStage.ADULT) is False
