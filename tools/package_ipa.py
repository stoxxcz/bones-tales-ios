"""Put a local RPG Maker VX Ace game in a Bones' Tales iOS runtime IPA."""

import argparse
import plistlib
import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from zipfile import ZIP_STORED, ZipFile, is_zipfile


GAME_FOLDERS = {'Audio', 'Data', 'Fonts', 'Graphics', 'Movies'}
GAME_FILES = {'Game.ini', 'Game.rgss3a', 'System/Options.dt', 'mkxpz-touch.json'}
DEFAULT_TOUCH = Path(__file__).resolve().parents[1] / 'controls' / 'manor-ios.json'
CHUNK_SIZE = 1024 * 1024


def game_asset(path):
    return (
        path.as_posix() in GAME_FILES
        or (len(path.parts) > 1 and path.parts[0] in GAME_FOLDERS
            and path.suffix.lower() not in {'.dll', '.exe'})
    )


def archive_entries(archive):
    for member in archive.infolist():
        if member.is_dir():
            continue
        path = PurePosixPath(member.filename)
        if path.is_absolute() or '..' in path.parts or '\\' in member.filename:
            raise ValueError(f'Unexpected path in archive: {member.filename}')
        yield path, member


@contextmanager
def game_files(source):
    if source.is_dir():
        files = {
            relative: file
            for file in source.rglob('*')
            if file.is_file() and not file.is_symlink()
            for relative in [PurePosixPath(file.relative_to(source).as_posix())]
            if game_asset(relative)
        }
        yield files, lambda file: file.open('rb')
        return

    if not is_zipfile(source):
        raise ValueError('Pass a local ZIP archive or an unpacked game directory.')
    with ZipFile(source) as archive:
        entries = list(archive_entries(archive))
        roots = [path.parent for path, _ in entries if path.name == 'Game.ini']
        if len(roots) != 1:
            raise ValueError('The ZIP must contain a single Game.ini.')
        root = roots[0]
        files = {}
        for path, member in entries:
            if not path.is_relative_to(root):
                continue
            relative = path.relative_to(root)
            if not game_asset(relative):
                continue
            if relative in files:
                raise ValueError(f'Duplicate game file: {relative}')
            if member.flag_bits & 1:
                raise ValueError('Use an unpacked copy of the game for a password-protected ZIP.')
            files[relative] = member
        yield files, archive.open


def validate_game(files):
    if PurePosixPath('Game.ini') not in files:
        raise ValueError('Game.ini is missing.')
    scripts = {PurePosixPath('Game.rgss3a'), PurePosixPath('Data/Scripts.rvdata2')}
    if not scripts.intersection(files):
        raise ValueError('Game.rgss3a or Data/Scripts.rvdata2 is required.')
    if not any(path.parts[0] == 'Audio' for path in files):
        raise ValueError('The game directory is missing its Audio assets.')


def package(runtime_path, game_path, output_path, build_id):
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+-(?:en|ru)', build_id):
        raise ValueError('Use a build identifier like 0.31.4-en or 0.31.4-ru.')
    if output_path.exists():
        raise FileExistsError(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with game_files(game_path) as (files, open_game_file), ZipFile(runtime_path) as runtime:
        validate_game(files)
        entries = list(archive_entries(runtime))
        plists = [path for path, _ in entries if len(path.parts) == 3
                  and path.parts[0] == 'Payload' and path.parts[1].endswith('.app')
                  and path.name == 'Info.plist']
        if len(plists) != 1:
            raise ValueError('The runtime IPA must contain one iOS app.')
        info_path = plists[0]
        app = info_path.parent
        info = plistlib.loads(runtime.read(info_path.as_posix()))
        if info.get('CFBundleIdentifier') != 'io.github.stoxxcz.bonestales':
            raise ValueError('Use the BonesTales-runtime IPA from this project.')
        if app / info.get('CFBundleExecutable', '') not in dict(entries):
            raise ValueError('The runtime IPA is missing its executable.')
        if any(path.is_relative_to(app / 'ManorGame') for path, _ in entries):
            raise ValueError('The runtime IPA already contains a game.')
        version = build_id.partition('-')[0]
        info['CFBundleShortVersionString'] = version
        info['CFBundleVersion'] = version

        with tempfile.TemporaryDirectory(dir=output_path.parent) as temp:
            staged = Path(temp) / output_path.name
            with ZipFile(staged, 'w', compression=ZIP_STORED) as output:
                for path, member in entries:
                    if path == info_path:
                        output.writestr(path.as_posix(), plistlib.dumps(info))
                        continue
                    with runtime.open(member) as original, output.open(member, 'w') as destination:
                        shutil.copyfileobj(original, destination, CHUNK_SIZE)
                for path, member in files.items():
                    with open_game_file(member) as original, output.open((app / 'ManorGame' / path).as_posix(), 'w') as destination:
                        shutil.copyfileobj(original, destination, CHUNK_SIZE)
                if PurePosixPath('mkxpz-touch.json') not in files:
                    output.write(DEFAULT_TOUCH, (app / 'ManorGame' / 'mkxpz-touch.json').as_posix())
                output.writestr((app / 'ManorGame' / 'Build.txt').as_posix(), build_id + '\n')
            staged.rename(output_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('game', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--build-id', required=True)
    args = parser.parse_args()
    try:
        package(args.runtime, args.game, args.output, args.build_id)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(args.output)


if __name__ == '__main__':
    main()
