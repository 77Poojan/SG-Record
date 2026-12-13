import os
import subprocess
import tempfile

from celery import shared_task
from django.core.files import File
from django.utils import timezone

from .models import AudioRendition, Song


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def process_song_audio(self, song_uuid):
    try:
        song = Song.objects.select_for_update().get(uuid=song_uuid)
    except Song.DoesNotExist:
        return

    if song.processing_status == Song.ProcessingStatus.PROCESSING:
        return

    song.processing_status = Song.ProcessingStatus.PROCESSING
    song.processing_error = ""
    song.processing_attempts += 1
    song.processing_started_at = timezone.now()
    song.save(
        update_fields=[
            "processing_status",
            "processing_error",
            "processing_attempts",
            "processing_started_at",
        ]
    )

    try:
        if not song.original_audio:
            raise RuntimeError("Original audio file is missing.")

        with tempfile.TemporaryDirectory() as workdir:
            input_path = os.path.join(workdir, "original")
            with song.original_audio.open("rb") as source:
                with open(input_path, "wb") as target:
                    target.write(source.read())

            duration = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    input_path,
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            try:
                song.duration_seconds = max(0, int(float(duration.stdout.strip())))
            except (ValueError, TypeError):
                song.duration_seconds = 0

            for quality, bitrate in (("128K", "128k"), ("256K", "256k")):
                output_path = os.path.join(workdir, f"{quality}.mp3")
                subprocess.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-v",
                        "error",
                        "-i",
                        input_path,
                        "-vn",
                        "-codec:a",
                        "libmp3lame",
                        "-b:a",
                        bitrate,
                        output_path,
                    ],
                    check=True,
                )
                AudioRendition.objects.filter(song=song, quality=quality).delete()
                with open(output_path, "rb") as output:
                    rendition = AudioRendition(song=song, quality=quality, format="mp3")
                    rendition.file.save(
                        f"{song.uuid}-{quality}.mp3", File(output), save=True
                    )
                    rendition.size_bytes = os.path.getsize(output_path)
                    rendition.save(update_fields=["size_bytes"])

        song.processing_status = Song.ProcessingStatus.READY
        song.processing_finished_at = timezone.now()
        song.processing_error = ""
        song.save(
            update_fields=[
                "processing_status",
                "processing_finished_at",
                "processing_error",
                "duration_seconds",
            ]
        )
        return str(song.uuid)
    except Exception as exc:
        song.processing_status = Song.ProcessingStatus.FAILED
        song.processing_error = str(exc)
        song.processing_finished_at = timezone.now()
        song.save(
            update_fields=[
                "processing_status",
                "processing_error",
                "processing_finished_at",
            ]
        )
        return None
