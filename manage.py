#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def _agent_debug_migration_scan():
    # #region agent log
    import json
    import time
    from pathlib import Path

    log_path = Path(__file__).resolve().parent / ".cursor" / "debug-7ab91e.log"

    def emit(hypothesis_id, message, data):
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "sessionId": "7ab91e",
                "runId": "pre-fix",
                "hypothesisId": hypothesis_id,
                "location": "manage.py:_agent_debug_migration_scan",
                "message": message,
                "data": data,
                "timestamp": int(time.time() * 1000),
            }
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload) + "\n")
        except Exception:
            pass

    try:
        import django
        from django.apps import apps
        from django.conf import settings
        import pkgutil

        django.setup()
        local_apps = ["user", "role", "song", "core"]
        files_on_disk = {}
        discovered = {}
        for label in local_apps:
            config = apps.get_app_config(label)
            migrations_dir = Path(config.path) / "migrations"
            if migrations_dir.is_dir():
                files_on_disk[label] = sorted(
                    entry.name for entry in migrations_dir.iterdir()
                )
            else:
                files_on_disk[label] = None
            try:
                module = __import__(f"{label}.migrations", fromlist=["__path__"])
                discovered[label] = sorted(
                    name
                    for _, name, is_pkg in pkgutil.iter_modules(module.__path__)
                    if not is_pkg and name[0] not in "_~"
                )
            except Exception as exc:
                discovered[label] = [f"import_error:{type(exc).__name__}:{exc}"]
        emit("A", "migration files on disk", {"files": files_on_disk})
        emit("B", "migration modules Django can import", {"modules": discovered})
        emit(
            "D",
            "app registration",
            {
                "installed_local_apps": [
                    name for name in settings.INSTALLED_APPS if name in local_apps
                ],
                "migration_modules_setting": dict(
                    getattr(settings, "MIGRATION_MODULES", {}) or {}
                ),
                "auth_user_model": settings.AUTH_USER_MODEL,
            },
        )
        dependencies = {}
        for label, names in discovered.items():
            for name in names:
                if str(name).startswith("import_error"):
                    continue
                module = __import__(
                    f"{label}.migrations.{name}", fromlist=["Migration"]
                )
                migration = getattr(module, "Migration", None)
                if migration is None:
                    continue
                dependencies[f"{label}.{name}"] = [
                    list(item) if isinstance(item, tuple) else item
                    for item in getattr(migration, "dependencies", [])
                ]
        emit("C", "declared migration dependencies", {"dependencies": dependencies})
        known = {
            (label, name)
            for label, names in discovered.items()
            for name in names
            if not str(name).startswith("import_error")
        }
        unresolved = []
        for migration_key, dependency_list in dependencies.items():
            for dependency in dependency_list:
                if not isinstance(dependency, list) or len(dependency) != 2:
                    continue
                app_label, migration_name = dependency
                if app_label in local_apps and (
                    not discovered.get(app_label)
                    or (app_label, migration_name) not in known
                ):
                    unresolved.append(
                        {
                            "migration": migration_key,
                            "depends_on": dependency,
                            "discovered_for_app": discovered.get(app_label),
                        }
                    )
        emit("E", "unresolved local migration dependencies", {"unresolved": unresolved})
    except Exception as exc:
        emit("A", "migration scan failed", {"error": f"{type(exc).__name__}: {exc}"})
    # #endregion


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sg_record.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    if "migrate" in sys.argv:
        _agent_debug_migration_scan()
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
