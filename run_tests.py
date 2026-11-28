from pathlib import Path
import subprocess
import sys


def run_tests(repository_path):
    #Check that the supplied folder exists.
    repository = Path(repository_path).expanduser().resolve()

    if not repository.is_dir():
        raise ValueError("The repository folder does not exist.")

    #Run pytest using the same Python interpreter as this script.
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-v"],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=60,
    )

    #Return the exit code and captured terminal output.
    return result.returncode, result.stdout + result.stderr


def main():
    repository_path = input("Demo repository path: ").strip().strip('"')

    try:
        exit_code, output = run_tests(repository_path)
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"Could not run tests: {error}")
        return

    print(output)

    if exit_code == 0:
        print("All tests passed.")
    elif exit_code == 1:
        print("Tests failed.")
    else:
        print(f"The test run encountered an error. Exit code: {exit_code}")


if __name__ == "__main__":
    main()