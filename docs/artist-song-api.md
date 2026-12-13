# Artist Song Management API

The artist API is available under `/api/v1/artist/`. All endpoints require JWT,
OAuth2, session, or basic authentication. Requests use the application's
authenticated user as the artist owner; an administrator can view and manage
all resources.

## Authentication

Obtain a token from `POST /api/token-auth/`:

```json
{
  "username": "artist@example.test",
  "password": "..."
}
```

Send the access token in every request:

```http
Authorization: JWT <access-token>
```

## Songs

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/v1/artist/songs/` | Create a song |
| `GET` | `/api/v1/artist/songs/` | List owned songs |
| `GET` | `/api/v1/artist/songs/{uuid}/` | Retrieve a song |
| `PATCH` | `/api/v1/artist/songs/{uuid}/` | Update metadata |
| `DELETE` | `/api/v1/artist/songs/{uuid}/` | Delete a song |
| `POST` | `/api/v1/artist/songs/{uuid}/upload/` | Upload or replace original audio |
| `GET` | `/api/v1/artist/songs/{uuid}/processing-status/` | Inspect processing and renditions |
| `POST` | `/api/v1/artist/songs/{uuid}/retry-processing/` | Retry failed processing |
| `POST` | `/api/v1/artist/songs/{uuid}/publish/` | Publish a ready song |
| `POST` | `/api/v1/artist/songs/{uuid}/unpublish/` | Unpublish a song |

Create request:

```json
{
  "title": "Midnight Drive",
  "genre": "Electronic",
  "album": null
}
```

The list endpoint supports:

- `search=<title>`
- `album=<album uuid>`
- `genre=<genre>`
- `is_published=true|false`
- `processing_status=PENDING|PROCESSING|READY|FAILED`
- `ordering=created_at|-created_at|play_count|-play_count|song_rating|-song_rating`
- `page=<number>` and `page_size=<size>`

Upload uses `multipart/form-data` with a `file` field. Supported extensions are
MP3, M4A, AAC, WAV, FLAC, and OGG. The default maximum size is 100 MiB and is
configured with `ARTIST_AUDIO_UPLOAD_MAX_BYTES`.

## Processing workflow

1. Create a song.
2. Upload original audio.
3. The API queues `song.tasks.process_song_audio` in Celery.
4. The worker downloads the object through Django storage and invokes FFprobe
   and FFmpeg.
5. It creates 128 kbps and 256 kbps MP3 renditions.
6. The song becomes `READY` when both renditions are stored.
7. The artist publishes it.

The processing state is one of `PENDING`, `PROCESSING`, `READY`, or `FAILED`.
A failed task records `processing_error`; retrying is allowed after failure.
Publishing is rejected unless processing is `READY` and renditions exist.

## Albums

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/v1/artist/albums/` | List owned albums |
| `POST` | `/api/v1/artist/albums/` | Create an album |
| `GET` | `/api/v1/artist/albums/{uuid}/` | Retrieve an album |
| `PATCH` | `/api/v1/artist/albums/{uuid}/` | Update an album |
| `DELETE` | `/api/v1/artist/albums/{uuid}/` | Delete an album |
| `POST` | `/api/v1/artist/albums/{uuid}/songs/` | Add an owned song |
| `DELETE` | `/api/v1/artist/albums/{uuid}/songs/{song_uuid}/` | Remove a song |

Add-song request:

```json
{
  "song_uuid": "b833cad5-7a01-4f30-bbb2-4ba27b2b626f"
}
```

Albums are optional; songs may remain standalone.

## Dashboard

`GET /api/v1/artist/dashboard/` returns:

```json
{
  "total_songs": 12,
  "published_songs": 8,
  "unpublished_songs": 4,
  "processing_songs": 1,
  "failed_songs": 1,
  "total_plays": 14253
}
```

## Storage and delivery

Local development uses Django media storage. For S3-compatible storage, set:

| Variable | Purpose |
| --- | --- |
| `USE_S3_STORAGE=true` | Enable django-storages |
| `AWS_STORAGE_BUCKET_NAME` | Bucket name |
| `AWS_S3_REGION_NAME` | Bucket region |
| `AWS_S3_ENDPOINT_URL` | Endpoint for DigitalOcean Spaces or another S3-compatible provider |
| `AWS_ACCESS_KEY_ID` | Storage access key |
| `AWS_SECRET_ACCESS_KEY` | Storage secret |
| `AUDIO_CDN_URL` | Optional CDN origin for delivery |

Object URLs use signed query strings when S3 storage is enabled. Do not expose
original object keys in API responses. The API exposes rendition metadata and
URLs only.

## Error responses

Validation errors use DRF's standard structure:

```json
{
  "file": ["Unsupported audio format. Allowed: mp3, m4a, aac, wav, flac, ogg."]
}
```

Authentication failures return `401`; forbidden resources return `403`;
missing resources return `404`; invalid workflow transitions return `400`; and
duplicate active processing returns `409`.
