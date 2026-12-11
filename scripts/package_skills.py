import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "skill-packages.json"


def load_project_paths(config_path: Path) -> list[str]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    projects = config.get("projects") if isinstance(config, dict) else None
    if not isinstance(projects, list) or not projects:
        raise ValueError(f"'projects' must be a non-empty list in {config_path}")
    if any(not isinstance(project, str) or not project.strip() for project in projects):
        raise ValueError(f"Every project entry must be a non-empty path in {config_path}")
    return projects


def package_projects(root: Path, project_paths: list[str]) -> list[Path]:
    root = root.resolve()
    discovered = []
    package_paths = set()

    for configured_path in project_paths:
        relative_path = Path(configured_path)
        if relative_path.is_absolute():
            raise ValueError(f"Project path must be relative to the repository: {configured_path}")

        project_dir = (root / relative_path).resolve()
        try:
            project_dir.relative_to(root)
        except ValueError as error:
            raise ValueError(f"Project path must stay inside the repository: {configured_path}") from error
        if not project_dir.is_dir():
            raise FileNotFoundError(f"Configured project directory not found: {project_dir}")

        skill_root = project_dir / "skill"
        if not skill_root.is_dir():
            raise FileNotFoundError(f"Skill directory not found in configured project: {skill_root}")

        skill_dirs = sorted(
            path for path in skill_root.iterdir()
            if path.is_dir() and (path / "SKILL.md").is_file()
        )
        if not skill_dirs:
            raise FileNotFoundError(f"No skill packages (SKILL.md) found in: {skill_root}")

        for skill_dir in skill_dirs:
            package_path = root / "dist" / project_dir.name / "skill" / f"{skill_dir.name}.zip"
            if package_path in package_paths:
                raise ValueError(f"Multiple projects resolve to the same output path: {package_path}")
            package_paths.add(package_path)
            discovered.append((skill_dir, package_path))

    outputs = []
    for skill_dir, package_path in discovered:
        files = sorted(path for path in skill_dir.rglob("*") if path.is_file())
        package_path.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(package_path, "w", compression=ZIP_DEFLATED) as package:
            for path in files:
                package.write(path, path.relative_to(skill_dir).as_posix())
        print(f"Packaged {len(files)} files: {package_path}")
        outputs.append(package_path)

    return outputs


def main() -> None:
    project_paths = load_project_paths(CONFIG_PATH)
    package_projects(ROOT, project_paths)


if __name__ == "__main__":
    main()
