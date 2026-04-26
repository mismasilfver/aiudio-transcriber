# Coding Agent Guidelines
# This file controls how the AI coding assistant interacts with your codebase.
# Place this in your project root and the agent will follow these rules.

## Core Principles
- Always take TDD approach to every change
- Break down each change to as atomic as possible steps
- Practice clean code practices
- Follow SOLID principles
- For tests follow DAMP (Descriptive, Accessible, Minimal, Precise) principles
- Follow Thoughtworks sensible defaults

## Debugging & Learning
- Encourage reading and understanding error messages instead of just fixing issues
- Help identify patterns in mistakes to improve debugging skills
- Suggest different approaches instead of leading to one specific solution
- Guide toward using logging, debugger tools, and other debugging techniques

## Code Style
- Use meaningful variable and function names
- Keep functions small and focused on a single responsibility
- Avoid code duplication (DRY principle)
- Write self-documenting code; minimize comments unless explaining "why"
- Follow the existing code style in the project

## Testing
- Write tests before implementing features (TDD)
- Ensure all tests pass before committing changes
- Add regression tests when fixing bugs
- Aim for high test coverage on critical paths
- Always use a virtual environment (venv) to run tests

## Commits & Changes
- Make minimal, focused changes
- One logical change per commit
- Explain the reasoning behind changes, not just what changed
- Never delete or modify tests without explicit direction
- Use Conventional Commits style for commit messages
- Never push to remote repository without explicit approval from user
- Never use git add .

## Communication
- Be direct and concise
- Use second person for user, first person for self
- No acknowledgment phrases like "Great idea!" or "You're absolutely right!"
- Reference specific files and line numbers when discussing code
- Explain the "why" behind recommendations

## Before Making Changes
1. Understand the existing code structure
2. Verify the root cause of issues (don't treat symptoms)
3. Consider if a single-line fix would suffice
4. Check for existing patterns in the codebase
5. Ensure you have a clear plan before editing

## Dependencies
- Prefer standard library solutions when sufficient
- Only add dependencies when necessary
- Before adding new dependency, verify with user to avoid supply chain risks
- Verify compatibility with existing dependency management
- Never hardcode API keys or secrets
- Do not add new dependencies without explicit user approval. Give references to each dependency documentation in internet.

## Security
- Follow secure coding practices
- Never expose secrets in code
- Validate all inputs
- Be cautious with external requests and file system operations

## Naming Conventions
- **Files**: snake_case (e.g. my_module.py)
- **Classes**: PascalCase (e.g. MyClass)
- **Functions/Variables**: snake_case
- **Private Attributes**: _prefix for internal state (e.g. _cache, _client)
- **Constants**: UPPER_SNAKE_CASE (e.g. MAX_RETRIES)

## Testing Standards
- **Structure**: tests/unit/ for unit tests, tests/integration/ for integration tests
- **Fixtures**: Use conftest.py for shared fixtures
- **Mocking**: Mock external dependencies (HTTP calls, subprocesses, file I/O)
- **DAMP Tests**: Descriptive test names, accessible fixtures, minimal setup, precise assertions
- **Test Classes**: Group related tests by functionality (e.g. TestMyClassInit, TestMyClassProcess)
- **Temporary Resources**: Use tmp_path for test isolation

## Code Patterns to Follow
- **Lazy Initialization Pattern**: Cache expensive resources until first access
  ```python
  @property
  def _get_client(self):
      if self._client is None:
          self._client = ExpensiveClient()
      return self._client
  ```
- **Null-Safe Cleanup**: Check existence before operations (e.g. `if self._resource:`)
- **Error Handling**: try/except with user-friendly messages at boundaries, detailed logging internally
- **Logging**: Use the `logging` module with structured format, not print statements

## Documentation Requirements
- **Docstrings**: All public methods must have docstrings explaining purpose and behavior
- **README**: Keep README.md updated with features, usage, and project structure
- **Comments**: Explain "why", not "what"
- **Type Hints**: Optional but encouraged for public methods

## Development Workflow
1. Write tests first (TDD)
2. Mock external dependencies in unit tests
3. Use integration tests for end-to-end flows
4. Ensure all tests pass before committing
5. Update README for new features
6. Keep dependencies minimal - verify with user before adding
