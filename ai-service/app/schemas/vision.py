"""Request and response contracts for Qwen image understanding."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.image_input import MAX_IMAGE_REFERENCE_CHARS, validate_image_reference


class VisionAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    prompt: str = Field(
        default="Describe the visible clothing and accessories, including colors and patterns.",
        min_length=1,
        max_length=2000,
    )
    image_url: str = Field(min_length=1, max_length=MAX_IMAGE_REFERENCE_CHARS)

    @field_validator("image_url")
    @classmethod
    def _validate_image(cls, value: str) -> str:
        return validate_image_reference(value)


class VisionClothingItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    category: str = Field(min_length=1, max_length=80)
    visible_color: str = Field(default="", max_length=100)
    pattern: str = Field(default="", max_length=100)
    visible_details: str = Field(default="", max_length=300)


class VisionAnalyzeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    description: str = Field(min_length=1, max_length=2000)
    items: list[VisionClothingItem] = Field(default_factory=list, max_length=20)
    uncertainties: list[str] = Field(default_factory=list, max_length=10)
    model: str = Field(min_length=1, max_length=100)
