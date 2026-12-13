from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from song.models import Album, Song
from song.tasks import process_song_audio
from user.models import UserTypeChoices

pytestmark = pytest.mark.django_db


def artist_client(django_user_model):
    artist = django_user_model.objects.create_user(
        username="artist",
        email="artist@example.test",
        password="Test-pass-123!",
        first_name="Test",
        last_name="Artist",
        user_type=UserTypeChoices.ARTIST,
    )
    client = APIClient()
    client.force_authenticate(artist)
    return client, artist


def test_artist_song_crud_is_scoped_to_owner(django_user_model):
    client, artist = artist_client(django_user_model)
    other = django_user_model.objects.create_user(
        username="other",
        email="other@example.test",
        password="Test-pass-123!",
        user_type=UserTypeChoices.ARTIST,
    )

    response = client.post(
        "/api/v1/artist/songs/", {"title": "Own song", "genre": "Rock"}
    )
    assert response.status_code == 201
    song = Song.objects.get(uuid=response.data["uuid"])
    assert song.created_by == artist

    other_client = APIClient()
    other_client.force_authenticate(other)
    assert other_client.get(f"/api/v1/artist/songs/{song.uuid}/").status_code == 404


def test_publish_requires_ready_audio(django_user_model):
    client, artist = artist_client(django_user_model)
    song = Song.objects.create(title="Blocked", created_by=artist)

    response = client.post(f"/api/v1/artist/songs/{song.uuid}/publish/")
    assert response.status_code == 400
    assert song.is_published is False


@patch("song.views.process_song_audio.apply_async")
def test_upload_dispatches_processing(apply_async, django_user_model):
    client, artist = artist_client(django_user_model)
    song = Song.objects.create(title="Upload", created_by=artist)
    audio = SimpleUploadedFile(
        "track.mp3",
        b"ID3" + b"\x00" * 100,
        content_type="audio/mpeg",
    )

    response = client.post(
        f"/api/v1/artist/songs/{song.uuid}/upload/",
        {"file": audio},
        format="multipart",
    )
    assert response.status_code == 202
    apply_async.assert_called_once_with(args=(str(song.uuid),))


def test_album_add_and_remove_song(django_user_model):
    client, artist = artist_client(django_user_model)
    album = Album.objects.create(artist=artist, title="Album")
    song = Song.objects.create(title="Track", created_by=artist)

    added = client.post(
        f"/api/v1/artist/albums/{album.uuid}/songs/",
        {"song_uuid": str(song.uuid)},
        format="json",
    )
    assert added.status_code == 200
    song.refresh_from_db()
    assert song.album == album

    removed = client.delete(f"/api/v1/artist/albums/{album.uuid}/songs/{song.uuid}/")
    assert removed.status_code == 204
    song.refresh_from_db()
    assert song.album is None


@patch("song.tasks.subprocess.run", side_effect=RuntimeError("ffmpeg failed"))
def test_processing_failure_is_recorded(mock_run, django_user_model):
    _client, artist = artist_client(django_user_model)
    song = Song.objects.create(title="Failure", created_by=artist)
    song.original_audio.save(
        "failure.mp3",
        SimpleUploadedFile("failure.mp3", b"ID3" + b"\x00" * 100),
        save=True,
    )

    process_song_audio(str(song.uuid))
    song.refresh_from_db()
    assert song.processing_status == Song.ProcessingStatus.FAILED
    assert "ffmpeg failed" in song.processing_error
