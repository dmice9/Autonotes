import base64
import io
from unittest.mock import MagicMock

import pytest
from PIL import Image

from ml.llm.exceptions import OllamaServiceError
from ml.pipeline.note_processor import NoteProcessor
from ml.schemas.events import NoteProcessingEvent

_TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAU0lEQVR4nJXN0QpAIQgD0Ln//+ddKIio1F1f1MHRACAJdlFSRPwAGB98w9l8wzWZhvviGB57a3hHteEzLQyzS5lhBjLDAjxNA27Tg8NYYDcuWOYDLL4wHSVYyIYAAAAASUVORK5CYII="
)


def _settings(*, enable_summary: bool = False):
    return MagicMock(
        ollama_enable_summary=enable_summary,
        ollama_multi_image_mode="sequential",
    )


def _blank_png():
    buffer = io.BytesIO()
    Image.new("RGB", (640, 480), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def test_uniform_images_fail_without_model_call():
    s3 = MagicMock()
    s3.download_objects.return_value = [_blank_png(), _blank_png()]
    ollama = MagicMock()
    result = NoteProcessor(s3, ollama, _settings()).process(
        NoteProcessingEvent(note_id=18, bucket_name="b", file_paths=["blank1.png", "blank2.png"])
    )
    assert result.status == "FAILED"
    assert "однотонные" in result.error_message
    assert result.recognized_text is None
    assert result.summary_text is None
    ollama.chat_vision.assert_not_called()
    ollama.chat_text.assert_not_called()


def test_blank_page_does_not_reject_other_page_with_content():
    s3 = MagicMock()
    s3.download_objects.return_value = [_blank_png(), _TINY_PNG]
    ollama = MagicMock()
    ollama.chat_vision.return_value = "Recognized lecture text"
    result = NoteProcessor(s3, ollama, _settings()).process(
        NoteProcessingEvent(note_id=19, bucket_name="b", file_paths=["blank.png", "text.png"])
    )
    assert result.status == "COMPLETED"
    ollama.chat_vision.assert_called_once()


def test_process_success():
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = "Recognized lecture text"
    ollama.chat_text.return_value = "## Summary\nKey points"

    processor = NoteProcessor(s3_client=s3, ollama_client=ollama, settings=_settings())
    event = NoteProcessingEvent(
        note_id=10,
        bucket_name="lecture-notes",
        file_paths=["user/page1.jpg"],
    )

    result = processor.process(event)

    assert result.status == "COMPLETED"
    assert result.note_id == 10
    assert result.recognized_text == "Recognized lecture text"
    assert result.summary_text == "Recognized lecture text"
    s3.download_objects.assert_called_once_with("lecture-notes", ["user/page1.jpg"])
    ollama.chat_vision.assert_called_once()
    ollama.chat_text.assert_not_called()


def test_t3_process_success_with_summary_enabled():
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = "Recognized lecture text"
    ollama.chat_text.return_value = "## Summary\nKey points"

    processor = NoteProcessor(
        s3_client=s3,
        ollama_client=ollama,
        settings=_settings(enable_summary=True),
    )
    event = NoteProcessingEvent(
        note_id=11,
        bucket_name="lecture-notes",
        file_paths=["user/page1.jpg"],
    )

    result = processor.process(event)

    assert result.status == "COMPLETED"
    assert result.summary_text == "## Summary\nKey points"
    ollama.chat_text.assert_called_once()


@pytest.mark.parametrize(
    "bad_summary",
    [
        "   ",
        "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!",
        "Recognized lecture text",
        "Не удалось составить конспект: недостаточно распознанного текста.",
        "Error: service unavailable",
    ],
)
def test_t5_process_summary_failure_returns_failed(bad_summary):
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = "Recognized lecture text"
    ollama.chat_text.return_value = bad_summary

    processor = NoteProcessor(
        s3_client=s3,
        ollama_client=ollama,
        settings=_settings(enable_summary=True),
    )
    event = NoteProcessingEvent(
        note_id=15,
        bucket_name="lecture-notes",
        file_paths=["user/page1.jpg"],
    )

    result = processor.process(event)

    assert result.status == "FAILED"
    assert result.recognized_text is None
    assert result.summary_text is None
    assert "Не удалось составить конспект" in result.error_message
    assert ollama.chat_text.call_count == 2


def test_process_fails_when_no_text_recognized():
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = "   "

    processor = NoteProcessor(s3_client=s3, ollama_client=ollama, settings=_settings())
    event = NoteProcessingEvent(note_id=5, bucket_name="b", file_paths=["k.jpg"])

    result = processor.process(event)

    assert result.status == "FAILED"
    assert "Не удалось распознать" in (result.error_message or "")


def test_process_fails_on_ollama_service_error():
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.side_effect = OllamaServiceError("Недостаточно RAM для модели Ollama.")

    processor = NoteProcessor(s3_client=s3, ollama_client=ollama, settings=_settings())
    event = NoteProcessingEvent(note_id=9, bucket_name="b", file_paths=["k.jpg"])

    result = processor.process(event)

    assert result.status == "FAILED"
    assert result.error_message == "Недостаточно RAM для модели Ollama."


def test_process_fails_when_s3_missing():
    s3 = MagicMock()
    s3.download_objects.side_effect = FileNotFoundError("Object not found: k.jpg")

    processor = NoteProcessor(s3_client=s3, ollama_client=MagicMock(), settings=_settings())
    event = NoteProcessingEvent(note_id=7, bucket_name="b", file_paths=["k.jpg"])

    result = processor.process(event)

    assert result.status == "FAILED"
    assert "not found" in (result.error_message or "").lower()


def test_process_fails_on_degenerate_ocr():
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"

    processor = NoteProcessor(s3_client=s3, ollama_client=ollama, settings=_settings())
    event = NoteProcessingEvent(note_id=12, bucket_name="b", file_paths=["k.jpg"])

    result = processor.process(event)

    assert result.status == "FAILED"
    assert "повторяющиеся" in (result.error_message or "").lower()
    assert ollama.chat_vision.call_count >= 2

def test_process_wraps_latex_line_without_delimiters():
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = r"\\frac{a+b}{c} = d"

    processor = NoteProcessor(s3_client=s3, ollama_client=ollama, settings=_settings())
    event = NoteProcessingEvent(note_id=13, bucket_name="b", file_paths=["k.jpg"])

    result = processor.process(event)

    assert result.status == "COMPLETED"
    assert result.recognized_text == r"\[\\frac{a+b}{c} = d\]"


def test_process_normalizes_matrix_single_slash_linebreak():
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = (
        r"\begin{pmatrix}a & b \ c & d\end{pmatrix}"
    )

    processor = NoteProcessor(s3_client=s3, ollama_client=ollama, settings=_settings())
    event = NoteProcessingEvent(note_id=14, bucket_name="b", file_paths=["k.jpg"])

    result = processor.process(event)

    assert result.status == "COMPLETED"
    assert result.recognized_text == r"\[\begin{pmatrix}a & b \\ c & d\end{pmatrix}\]"


@pytest.mark.parametrize(
    "bad_summary",
    [
        "Recognized lecture text",
        " ",
        "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!",
        "Не удалось составить конспект: недостаточно распознанного текста.",
    ],
)
def test_t4_process_summary_retries_unusable_answer(bad_summary):
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]

    ollama = MagicMock()
    ollama.chat_vision.return_value = "Recognized lecture text"
    ollama.chat_text.side_effect = [
        bad_summary,
        "## Ключевые идеи\n- Краткий конспект",
    ]

    processor = NoteProcessor(
        s3_client=s3,
        ollama_client=ollama,
        settings=_settings(enable_summary=True),
    )
    event = NoteProcessingEvent(
        note_id=16,
        bucket_name="lecture-notes",
        file_paths=["user/page1.jpg"],
    )

    result = processor.process(event)

    assert result.status == "COMPLETED"
    assert result.recognized_text == "Recognized lecture text"
    assert result.summary_text == "## Ключевые идеи\n- Краткий конспект"
    assert ollama.chat_text.call_count == 2
    assert all(call.kwargs["temperature"] == 0.0 for call in ollama.chat_text.call_args_list)


@pytest.mark.parametrize(
    "error",
    [
        OllamaServiceError("Ошибка Ollama: service unavailable"),
        ConnectionError("Ollama unavailable: connection refused"),
    ],
)
@pytest.mark.parametrize("after_retry", [False, True])
def test_t6_summary_service_failure_after_good_ocr(error, after_retry):
    s3 = MagicMock()
    s3.download_objects.return_value = [_TINY_PNG]
    ollama = MagicMock()
    ollama.chat_vision.return_value = "Recognized lecture text"
    ollama.chat_text.side_effect = [" ", error] if after_retry else error
    processor = NoteProcessor(s3, ollama, _settings(enable_summary=True))

    result = processor.process(NoteProcessingEvent(note_id=17, bucket_name="b", file_paths=["page.png"]))

    assert result.status == "FAILED"
    assert result.error_message == str(error)
    assert result.summary_text is None
    assert result.recognized_text is None
    ollama.chat_vision.assert_called_once()
    assert ollama.chat_text.call_count == (2 if after_retry else 1)
