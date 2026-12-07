import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from run_tests import run_tests


def run_git(repository, arguments):
    #Unpack the arguments list to build and run the Git command
    result = subprocess.run(
        ["git", *arguments],
        cwd=repository,
        #Capture the output so it can be used later instead of printed
        capture_output=True,
        text=True,
        encoding="utf-8",
        #Replace unreadable characters instead of stopping the command
        errors="replace",
        timeout=30,
    )

    #A nonzero return code means the Git command failed
    if result.returncode != 0:
        raise ValueError(result.stderr.strip())

    #Return the command output without extra whitespace at either end
    return result.stdout.strip()


def collect_evidence(repository_path):
    #Convert the supplied path into an absolute folder path
    repository = Path(repository_path).expanduser().resolve()

    if not repository.is_dir():
        raise ValueError("The repository folder does not exist.")

    #Get uncommitted changes with an empty result meaning the checkout is clean
    changes = run_git(repository, ["status", "--porcelain"])

    if changes:
        raise ValueError(
            "Commit or stash your demo changes before collecting evidence."
        )

    #Save the unique ID of the currently checked out commit
    commit_id = run_git(repository, ["rev-parse", "HEAD"])

    #Get the commit changes without metadata or external diff and conversion tools
    commit_diff = run_git(
        repository,
        ["show", "--format=", "--no-ext-diff", "--no-textconv", "HEAD"],
    )

    #Call the imported test runner to capture the test results
    exit_code, test_output = run_tests(repository)

    #Accept passed or failed tests but reject errors with running the tests
    if exit_code not in (0, 1):
        raise ValueError(
            f"Pytest could not complete normally:\n{test_output}"
        )

    #List tracked files with the double dash separating options from folder paths
    tracked_files = run_git(
        repository,
        ["ls-files", "--", "order_app", "tests"],
    )

    #Map each filename to its contents
    source_files = {}

    #Split the Git output into individual filenames
    for filename in tracked_files.splitlines():
        #Join the repository folder with the relative file path
        file_path = repository / filename

        #Only collect Python files
        if file_path.suffix == ".py":
            source_files[filename] = file_path.read_text(encoding="utf-8")

    if not source_files:
        raise ValueError(
            "No tracked Python files found in order_app or tests."
        )

    #Check whether the files or commit changed during evidence collection
    current_commit = run_git(repository, ["rev-parse", "HEAD"])
    changes = run_git(repository, ["status", "--porcelain"])

    if current_commit != commit_id or changes:
        raise ValueError(
            "The demo repository changed during collection. Run it again."
        )

    #Combine the evidence into one record with a consistent UTC timestamp
    return {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "commit_id": commit_id,
        "test_exit_code": exit_code,
        "test_output": test_output,
        "commit_diff": commit_diff,
        "source_files": source_files,
    }


def main():
    #Remove surrounding whitespace and quotes from a pasted folder path
    repository_path = input("Demo repository path: ").strip().strip('"')

    try:
        evidence = collect_evidence(repository_path)

        #Save evidence beside this script regardless of where it is run from
        output_folder = Path(__file__).resolve().parent / "evidence"

        #Create the folder if needed and allow it to already exist
        output_folder.mkdir(exist_ok=True)

        #Include microseconds in the filename to avoid overwriting earlier runs
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        output_file = output_folder / f"failure_{timestamp}.json"

        #Convert the dictionary into JSON with indentation for readability
        output_file.write_text(
            json.dumps(evidence, indent=4),
            encoding="utf-8",
        )

    #Handle invalid paths and file errors and commands that take too long
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"Could not collect evidence: {error}")
        return

    print(f"\nEvidence saved to: {output_file}")
    print(f"Commit: {evidence['commit_id']}")
    print(f"Python files collected: {len(evidence['source_files'])}")
    print(f"Test exit code: {evidence['test_exit_code']}")



if __name__ == "__main__":
    main()