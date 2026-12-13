import mimetypes

from django.conf import settings
from rest_framework import serializers

SUPPORTED_AUDIO_EXTENSIONS = {".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg"}
SUPPORTED_AUDIO_MIME_TYPES = {
    "audio/mpeg",
    "audio/mp4",
    "audio/aac",
    "audio/wav",
    "audio/x-wav",
    "audio/flac",
    "audio/x-flac",
    "audio/ogg",
    "application/octet-stream",
}


def validate_audio_upload(uploaded_file):
    max_size = getattr(settings, "ARTIST_AUDIO_UPLOAD_MAX_BYTES", 100 * 1024 * 1024)
    name = uploaded_file.name.lower()
    extension = "." + name.rsplit(".", 1)[-1] if "." in name else ""

    if extension not in SUPPORTED_AUDIO_EXTENSIONS:
        raise serializers.ValidationError(
            {
                "file": (
                    "Unsupported audio format. Allowed: mp3, m4a, aac, wav, "
                    "flac, ogg."
                )
            }
        )
    if uploaded_file.size > max_size:
        raise serializers.ValidationError(
            {"file": f"File exceeds the {max_size // (1024 * 1024)} MB upload limit."}
        )

    content_type = (
        getattr(uploaded_file, "content_type", "") or mimetypes.guess_type(name)[0]
    )
    if content_type and content_type not in SUPPORTED_AUDIO_MIME_TYPES:
        raise serializers.ValidationError({"file": "Unsupported audio MIME type."})

    header = uploaded_file.read(64)
    uploaded_file.seek(0)
    if not header:
        raise serializers.ValidationError({"file": "The uploaded file is empty."})
