#!/usr/bin/env python3

from pathlib import Path


class ProjectStructureScanner:
    DEFAULT_EXCLUDES = {
        "__pycache__",
        ".git",
        ".gitignore",
        ".env",
        ".venv",
        "venv",
        "node_modules",
        ".next",
        "dist",
        "build",
        ".DS_Store",
        "*.pyc",
        ".idea",
        ".vscode",
    }

    def __init__(
        self,
        root_path: str,
        exclude: set[str] | None = None,
        include_extensions: set[str] | None = None,
        max_depth: int | None = None,
    ):
        self.root_path = Path(root_path).resolve()
        self.exclude = exclude or self.DEFAULT_EXCLUDES
        self.include_extensions = include_extensions or set()
        self.max_depth = max_depth

        if not self.root_path.exists():
            raise ValueError(f"Path does not exist: {self.root_path}")
        if not self.root_path.is_dir():
            raise ValueError(f"Path is not a directory: {self.root_path}")

    def _should_exclude(self, name: str) -> bool:
        if name in self.exclude:
            return True
        if name.startswith("."):
            return True
        return False

    def _should_include_file(self, file_path: Path) -> bool:
        if not self.include_extensions:
            return True
        return file_path.suffix in self.include_extensions

    def _get_tree_structure(self, directory: Path, prefix: str = "", depth: int = 0) -> list[str]:
        if self.max_depth is not None and depth > self.max_depth:
            return []

        lines = []

        try:
            entries = sorted(directory.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except PermissionError:
            return [f"{prefix}└── [Permission Denied]"]

        filtered_entries = []
        for entry in entries:
            if self._should_exclude(entry.name):
                continue
            if entry.is_file() and not self._should_include_file(entry):
                continue
            filtered_entries.append(entry)

        for i, entry in enumerate(filtered_entries):
            is_last = i == len(filtered_entries) - 1

            connector = "└── " if is_last else "├── "

            if entry.is_dir():
                lines.append(f"{prefix}{connector}{entry.name}/")

                extension = "    " if is_last else "│   "

                lines.extend(self._get_tree_structure(entry, prefix + extension, depth + 1))
            else:
                lines.append(f"{prefix}{connector}{entry.name}")

        return lines

    def scan(self) -> str:
        root_name = self.root_path.name or str(self.root_path)
        lines = [f"{root_name}/"]
        lines.extend(self._get_tree_structure(self.root_path))
        return "\n".join(lines)

    def save_to_file(self, output_path: str) -> str:
        tree = self.scan()
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(tree + "\n")

        return str(output_file)


def get_project_root() -> Path:
    current_file = Path(__file__).resolve()
    return current_file.parent.parent.parent


def scan_frontend_structure(output_file: str = None) -> str:
    project_root = get_project_root()
    frontend_src = project_root / "frontend" / "src"

    if not frontend_src.exists():
        raise ValueError(f"Frontend src directory not found: {frontend_src}")

    if output_file is None:
        output_file = project_root / "frontend" / "src" / "frontend_structure.txt"

    scanner = ProjectStructureScanner(str(frontend_src))
    tree = scanner.scan()

    scanner.save_to_file(str(output_file))
    print(f"[OK] Frontend structure saved to: {output_file}")

    return tree


def scan_backend_structure(output_file: str = None) -> str:
    project_root = get_project_root()
    backend_dir = project_root / "backend"

    if not backend_dir.exists():
        raise ValueError(f"Backend directory not found: {backend_dir}")

    if output_file is None:
        output_file = project_root / "backend" / "backend_structure.txt"

    scanner = ProjectStructureScanner(str(backend_dir))
    tree = scanner.scan()

    scanner.save_to_file(str(output_file))
    print(f"[OK] Backend structure saved to: {output_file}")

    return tree


def scan_all_structures() -> dict:
    print("Scanning project structures...\n")

    frontend_tree = scan_frontend_structure()
    print()
    backend_tree = scan_backend_structure()

    print("\nAll structures generated successfully!")

    return {"frontend": frontend_tree, "backend": backend_tree}


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "frontend":
            output = sys.argv[2] if len(sys.argv) > 2 else None
            tree = scan_frontend_structure(output)
            print("\n" + tree)

        elif command == "backend":
            output = sys.argv[2] if len(sys.argv) > 2 else None
            tree = scan_backend_structure(output)
            print("\n" + tree)

        elif command == "all":
            scan_all_structures()

        elif command == "help" or command == "--help" or command == "-h":
            print(
                """
Project Structure Scanner
============================

Usage:
  python backend/utils/structure_scanner.py <command> [output_file]

Commands:
  frontend    Scan frontend structure only
  backend     Scan backend structure only
  all         Scan both frontend and backend structures
  help        Show this help message

Examples:
  # Scan both and save to default locations
  python backend/utils/structure_scanner.py all

  # Scan frontend to custom file
  python backend/utils/structure_scanner.py frontend custom/path/frontend.txt

  # Scan backend to custom file
  python backend/utils/structure_scanner.py backend custom/path/backend.txt

Default output locations:
  - Frontend: talent/frontend/src/frontend_structure.txt
  - Backend:  talent/backend/backend_structure.txt
            """
            )
        else:
            path = sys.argv[1]
            output = sys.argv[2] if len(sys.argv) > 2 else None

            scanner = ProjectStructureScanner(path)

            if output:
                scanner.save_to_file(output)
                print(f"Structure saved to: {output}")
            else:
                print(scanner.scan())
    else:
        scan_all_structures()
