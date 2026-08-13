"""Raised when a required AI model file is missing or cannot be loaded."""


class ModelNotAvailableError(RuntimeError):
    """Real inference cannot run because the model is unavailable."""

    def __init__(self, model_path: str, message: str | None = None) -> None:
        self.model_path = model_path
        detail = message or (
            f"AI model not available at '{model_path}'. "
            "Place the weights file there or configure YOLO_MODEL_PATH. "
            "The system will not invent fake detections."
        )
        super().__init__(detail)
