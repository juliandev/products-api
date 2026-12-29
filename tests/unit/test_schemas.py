import pytest
from pydantic import ValidationError

from app.schemas.product import ProductPatch


def test_patch_tracks_only_sent_fields():
    assert ProductPatch.model_validate({"stock": 1}).model_fields_set == {"stock"}


@pytest.mark.parametrize("data", [{}, {"stock": None}, {"id": "x"}])
def test_patch_rejects(data):
    with pytest.raises(ValidationError):
        ProductPatch.model_validate(data)
