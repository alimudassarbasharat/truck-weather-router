class PlanningError(Exception):
    """A problem we can explain to the user."""

    status_code = 422


class ProviderError(PlanningError):
    """A third party service failed or returned something unusable."""

    status_code = 502
