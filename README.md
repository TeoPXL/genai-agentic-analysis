# GenAI Agentic Analysis

## Overview
This project implements an advanced, agentic system for analyzing software source code to identify security vulnerabilities, architectural issues, and code quality improvements. Unlike static analysis tools, it uses Large Language Models (LLMs) to dynamically understand the project's technology stack and spawn specialized "expert" agents to analyze specific components.

## Architecture

![System Architecture](media/Diagram-analysis.webp)

The system follows a hierarchical agent architecture:

1.  **Orchestrator**: The central controller that manages the analysis lifecycle. It receives the input (file or directory), coordinates the Stack Analyser, spawns Experts, and aggregates the results.

2.  **Stack Analyser**: A specialized agent responsible for understanding the project structure. It operates in two steps:
    *   **File Selection**: Scans the file list to identify critical configuration and source files (e.g., `package.json`, `main.py`, `schema.graphql`).
    *   **Stack Determination**: Reads the selected files to identify the global technology stack (e.g., Python, React, Flask) and maps specific files to required Expert roles (e.g., "Flask Expert" for `backend/main.py`).

3.  **Dynamic Experts**: Based on the Stack Analyser's recommendations, the Orchestrator spawns specialized agents.
    *   **Domain Experts**: Focused on specific technologies (e.g., "Python Security Expert", "GraphQL API Expert").
    *   **General Experts**: Every analysis includes a "General Security Expert" and a "General Performance Expert" to catch broader, cross-cutting issues (e.g., memory leaks, logic flaws) that might be missed by stack-specific agents.

4.  **RAG (Retrieval-Augmented Generation)**: The system utilizes a Vector Store to maintain a memory of past findings.
    *   **Retrieval**: Before analyzing code, experts retrieve similar past findings to inform their analysis.
    *   **Learning**: Validated findings are embedded and saved back to the store, allowing the system to learn and improve over time.

## Features

*   **Project-Level Analysis**: Capable of scanning entire directories, understanding project structure, and dispatching files to relevant experts.
*   **Dynamic Stack Detection**: Automatically identifies languages, frameworks, and key libraries (e.g., Flask, Apollo, Pandas, MongoDB) to spawn the right experts.
*   **Comprehensive Coverage**: Combines specialized domain knowledge with general security and performance auditing.
*   **Performance Auditing**: Specifically tuned to detect resource exhaustion risks, N+1 queries, and memory leaks.
*   **Context-Aware Analysis**: Experts use RAG to leverage historical data and context.
*   **CLI Interface**: A command-line tool for easy integration into CI/CD pipelines with human-readable or JSON output.

## Usage

The system is containerized using Docker.

### Analyze a Project

To analyze a project directory, mount it to the container and run the `analyze.py` script:

```bash
docker-compose run -T severity_app python /app/analyze.py /app/projects/your_project_folder
```

### Analyze a Single File

You can also pipe content via stdin:

```bash
cat path/to/file.py | docker-compose run -T severity_app python /app/analyze.py
```

### JSON Output

For machine-readable output, use the `--json` flag:

```bash
docker-compose run -T severity_app python /app/analyze.py /app/projects/your_project_folder --json
```

## Example Output

Below is an example of the analysis report generated for a dummy vulnerable application containing Python (Flask), JavaScript (React), and GraphQL components.

```text
============================================================
ANALYSIS REPORT
============================================================

Detected Stack: Python, React, GraphQL, Flask

[HIGH] Concatenation of user input into the SQL query makes it vulnerable to SQL injection.
  Location: frontend/App.js:None
  Expert: React Specialist
  Suggestion: Use parameterized queries or prepare statements with placeholders for dynamic values, and avoid string concatenation. In this case, consider using `c.execute('SELECT * FROM users WHERE username=?', (username,))`.
----------------------------------------
[MEDIUM] No depth limit specified in the `recursiveUser` resolver, which could lead to performance issues and potential crashes.
  Location: backend/schema.graphql:None
  Expert: GraphQL API Expert
  Suggestion: Specify a reasonable depth limit for the recursive query or implement a caching mechanism to prevent excessive recursion.
----------------------------------------
[HIGH] Use of concatenation in SQL query makes it vulnerable to SQL injection
  Location: backend/schema.graphql:None
  Expert: GraphQL API Expert
  Suggestion: Use parameterized queries or prepare statements with placeholders for dynamic values, and avoid string concatenation.
----------------------------------------
[HIGH] Use of concatenation in SQL query makes it vulnerable to SQL injection.
  Location: backend/main.py:15
  Expert: Python Security Expert
  Suggestion: Use parameterized queries or prepare statements with placeholders for dynamic values, and avoid string concatenation. In this case, consider using `c.execute('SELECT * FROM users WHERE username=?', (username,))`. 
----------------------------------------
[HIGH] Use of concatenation in SQL query makes it vulnerable to SQL injection
  Location: backend/main.py:14
  Expert: Flask Expert
  Suggestion: Use parameterized queries or prepare statements with placeholders for dynamic values, and avoid string concatenation.
----------------------------------------

Total Issues Found: 5
============================================================
```

### Advanced Capabilities: Performance & Resource Analysis

The system can also detect subtle performance issues and resource exhaustion risks. For example, in a project using Flask and MongoDB (`data_processor_service`), it identified a potential Out-Of-Memory (OOM) vulnerability where a large dataset was loaded into a list without pagination.

**Code Snippet (`app.py`):**
```python
@app.route('/api/v1/events/active', methods=['GET'])
def get_active_events():
    # ...
    cursor = events_collection.find({"status": "active"})
    # Vulnerable: Loading potentially millions of records into memory
    events = list(cursor) 
    return jsonify(events)
```

**Analysis Output:**
```text
[MEDIUM] Potential Memory Exhaustion / N+1 Problem
  Location: app.py:16
  Expert: General Performance Expert
  Suggestion: The code fetches all documents and converts the cursor to a list, which loads the entire result set into memory. This can lead to OOM errors with large datasets. Use pagination (skip/limit) or stream the response.
```