# Deployment notes

v0.1 deliberately does not provide an automatic installer yet.

Recommended eventual deployment:

1. Create a dedicated controller venv, separate from `europe1890-win31210`.
2. `pip install -e D:\HWS\controller\hwsctl`
3. Copy/freeze `EUROPE1890_WINDOWS_EXECUTION_PLATFORM_QUALIFICATION_v1.0.0.json`
   under `D:\HWS\governance\`.
4. Run `hwsctl doctor --root D:\HWS`.
5. Qualify controller commands before enabling `run-job`.

Do not modify the frozen Europe-1890 venv to install controller dependencies.
