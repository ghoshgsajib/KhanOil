import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKUP_ROOT = ROOT / 'backups'

APP_FOLDERS = [
    'accounts',
    'dealers',
    'sales_officers',
    'products',
    'orders',
    'stock',
    'production',
    'notifications',
    'reports',
    'config',
    'templates',
    'media',
    'static',
]

ROOT_FILES = [
    'manage.py',
    'requirements.txt',
    'README.md',
    'db.sqlite3',
]


def create_backup(destination: Path | None = None) -> Path:
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = destination or BACKUP_ROOT / f'project_backup_{timestamp}'
    backup_dir.mkdir(parents=True, exist_ok=True)

    for file_name in ROOT_FILES:
        src = ROOT / file_name
        if src.exists():
            shutil.copy2(src, backup_dir / file_name)

    for folder_name in APP_FOLDERS:
        src = ROOT / folder_name
        if src.exists():
            dst = backup_dir / folder_name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)

    manifest = {
        'project_name': 'khanOil',
        'created_at': datetime.now().isoformat(),
        'database': 'db.sqlite3',
        'items': [
            str(p.relative_to(backup_dir)) for p in sorted(backup_dir.rglob('*')) if p.is_file()
        ],
    }

    (backup_dir / 'backup_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Backup created at: {backup_dir}')
    return backup_dir


def restore_backup(backup_path: str):
    source = Path(backup_path).resolve()
    if not source.exists():
        raise FileNotFoundError(f'Backup path not found: {source}')

    if not (source / 'backup_manifest.json').exists():
        raise FileNotFoundError(f'Manifest missing in backup: {source}')

    for file_name in ROOT_FILES:
        src = source / file_name
        if src.exists():
            dst = ROOT / file_name
            shutil.copy2(src, dst)

    for folder_name in APP_FOLDERS:
        src = source / folder_name
        if src.exists():
            dst = ROOT / folder_name
            if dst.exists():
                if dst.is_dir():
                    shutil.rmtree(dst)
                else:
                    dst.unlink()
            shutil.copytree(src, dst)

    print(f'Restored from: {source}')


def main():
    parser = argparse.ArgumentParser(description='Create or restore a full KhanOil project backup.')
    parser.add_argument('--restore', metavar='BACKUP_PATH', help='Path to the backup folder to restore')
    args = parser.parse_args()

    if args.restore:
        restore_backup(args.restore)
    else:
        create_backup()


if __name__ == '__main__':
    main()
