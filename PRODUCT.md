# Ship-It

## Platform

web

## Users

A person who wants to enter a software requirement and inspect the resulting build: plan, files, test output, debug diff, and download.

## Purpose

Ship-It coordinates a build and shows the actual stages and failures. Success is a downloadable project whose tests were run, or a clear blocked or failed result.

## Constraints

- No model API key is configured. The provider is deterministic and builds the TaskFlow example.
- Generated checks run in a child process with a cleaned environment and a timeout.
- This machine has no container runtime.
- Ship-It does not push, deploy, or call external services.
- The repository brief asks for a TaskFlow demonstration and honest limits.

## Stack

Python, FastAPI, SQLite, and a static workspace UI.

## Open decisions

A model-backed provider, container isolation, and optional GitHub publishing were not available in this environment.
