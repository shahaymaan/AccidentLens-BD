# Continuous integration and deployment

The GitHub Actions workflow `.github/workflows/ci.yml` runs on pushes, pull requests and manual dispatch. It checks Python syntax, builds both Docker images, starts the Compose application with a disposable test database and executes `scripts/ci_smoke_test.py`. It checks both service health endpoints, public synthetic examples, actual noncached protected model comparisons and contribution consistency, rejection of incomplete comparisons, protected endpoint authentication and input validation. When the image extraction route is present, it checks its authentication and invalid-input rejection without calling Gemini. Containers and test volumes are removed after the job.

An ephemeral application key is generated for each runner; no real API keys are required or included. No external news or generative AI requests and no research database writes are performed by these smoke tests. External provider behavior and browser interactions are verified separately. Docker images are built with the version-pinned dependencies and packaged model.

Deployment remains manual on Render to avoid unexpectedly resetting the ephemeral cloud SQLite database. Automatic deployment is not configured. This is continuous integration with a manual deployment workflow, not an automated production release pipeline.

## Reproduce locally

Start the Compose integration services with your own private local application key and ports 8001/8502, then run `python scripts/ci_smoke_test.py` in the same shell. The script reads the port and application-key environment variables. It does not write database records.

## Inspect results

Open the repository's **Actions** tab, select **AccidentLens BD CI**, and inspect the latest run for the relevant commit. Only a completed green run demonstrates a successful CI execution. Do not describe a pending or failed job as a pass.


## Recorded execution evidence

December 13, 2026: initial CI run at `225f299` passed. Runs #2 and #3 failed during the frontend HTTP readiness check with `ConnectionResetError`; Docker builds succeeded. The retry handler was extended to catch `ConnectionError` without skipping any tests. Run #4 at `2b6e6c6` passed in 56 seconds. The integrated local smoke tests also passed, including image authentication and invalid-image rejection. Live Gemini image extraction is verified separately, not called by CI.

![Actual successful integrated GitHub Actions run](screenshots/ci-success.webp)

[GitHub Actions history](https://github.com/shahaymaan/AccidentLens-BD/actions)
