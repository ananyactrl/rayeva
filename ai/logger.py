"""
AI call logger — persists every prompt + response to the `ai_logs` table.

Usage (inside a service):
    from ai.logger import log_ai_call
    log_ai_call(db, module="category_tagger", result=result_dict)
"""

from sqlalchemy.orm import Session

from database.models import AILog


def log_ai_call(
    db: Session,
    *,
    module: str,
    result: dict,
) -> AILog:
    """
    Write one row to `ai_logs` and flush so the caller can read the id.

    Parameters
    ----------
    db      : active SQLAlchemy session
    module  : logical module name (e.g. "category_tagger", "proposal_generator")
    result  : the dict returned by `AIClient.generate_json()`
    """
    record = AILog(
        module=module,
        prompt=result["prompt"],
        response=result["raw"],
        model=result["model"],
        tokens_used=result.get("tokens"),
        latency_ms=result.get("latency_ms"),
    )
    db.add(record)
    db.flush()          # assign id without committing the transaction
    return record
