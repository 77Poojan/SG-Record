"""Song, album, artist, and audio-processing models."""

import uuid

from django.conf import settings
from django.db import models


class Artist(models.Model):
    """Artist profile associated with songs."""

    name = models.CharField(max_length=50)
    artist_rating = models.DecimalField(
        max_digits=9,
        default=0,
        decimal_places=1,
    )

    class Meta:
        db_table = "user_artist"

    def __str__(self):
        return self.name


class Album(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    artist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="albums",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    release_date = models.DateField(null=True, blank=True)
    cover_image = models.ImageField(upload_to="albums/covers/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.title


class Song(models.Model):
    """Audio recording uploaded by a user."""

    class ProcessingStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        READY = "READY", "Ready"
        FAILED = "FAILED", "Failed"

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    title = models.CharField(max_length=255)
    artist = models.ForeignKey(
        Artist,
        on_delete=models.CASCADE,
        related_name="creator",
        null=True,
        blank=True,
    )
    song_file = models.FileField()
    song_rating = models.DecimalField(
        max_digits=9,
        default=0,
        decimal_places=1,
    )
    song_verified = models.BooleanField(default=False)
    genre = models.CharField(max_length=100, blank=True)
    album = models.ForeignKey(
        "Album",
        on_delete=models.SET_NULL,
        related_name="songs",
        null=True,
        blank=True,
    )
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    processing_status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.PENDING,
    )
    processing_error = models.TextField(blank=True)
    processing_attempts = models.PositiveIntegerField(default=0)
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_finished_at = models.DateTimeField(null=True, blank=True)
    original_audio = models.FileField(upload_to="songs/original/", blank=True)
    duration_seconds = models.PositiveIntegerField(default=0)
    play_count = models.PositiveBigIntegerField(default=0)
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)
    created_by = models.ForeignKey(
        "user.User",
        on_delete=models.CASCADE,
        related_name="added_by",
    )

    class Meta:
        db_table = "user_song"
        unique_together = (
            "id",
            "title",
        )
        default_permissions = ()
        permissions = (
            ("access_song", "Can list and get song"),
            ("modify_song", "Can create, update and delete song"),
        )
        ordering = ("-created_at",)

    def __str__(self):
        return self.title


class AudioRendition(models.Model):
    class Quality(models.TextChoices):
        KBPS_128 = "128K", "128 kbps"
        KBPS_256 = "256K", "256 kbps"

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    song = models.ForeignKey(
        Song,
        on_delete=models.CASCADE,
        related_name="renditions",
    )
    quality = models.CharField(max_length=10, choices=Quality.choices)
    format = models.CharField(max_length=20, default="mp3")
    file = models.FileField(upload_to="songs/renditions/")
    size_bytes = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("song", "quality", "format")
