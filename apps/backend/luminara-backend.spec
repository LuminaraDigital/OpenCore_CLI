# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Luminara Desktop backend (one-file)."""

import sys
from pathlib import Path

block_cipher = None

backend_dir = Path(SPECPATH)
repo_root = backend_dir.parent.parent

datas = [
    (str(repo_root / "packages" / "business-dna-schema"), "business_dna_schema"),
    (str(repo_root / "employees.yaml.example"), "."),
]

binaries = []
hiddenimports = [
    "app",
    "app.main",
    "app.config",
    "app.state",
    "app.db",
    "app.db.models",
    "app.db.session",
    "app.db.repositories",
    "app.api",
    "app.api.setup",
    "app.api.business_dna",
    "app.api.intelligence",
    "app.api.approvals",
    "app.api.leads",
    "app.api.connectors",
    "app.api.reports",
    "app.api.diagnostics",
    "app.services",
    "app.services.setup_service",
    "app.services.business_dna_api",
    "app.services.intelligence_service",
    "app.services.approval_service",
    "app.services.leads_service",
    "app.services.connectors_service",
    "app.services.reports_service",
    "app.services.sqlalchemy_approval_store",
    "app.jobs",
    "app.jobs.scheduler",
    "app.runtimes",
    "app.runtimes.ollama",
    "app.runtimes.qdrant",
    "app.runtimes.hermes",
    "app.runtimes.obliteratus",
    "uvicorn",
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "fastapi",
    "starlette",
    "sqlalchemy",
    "sqlalchemy.sql.default_comparator",
    "apscheduler",
    "apscheduler.schedulers.background",
    "httpx",
    "pydantic",
    "multipart",
    "services",
    "services.marketing_intelligence",
    "services.marketing_intelligence.engine",
    "services.connectors",
    "services.connectors.connector_manager",
    "services.security",
    "services.security.secret_store",
    "services.approval_service",
    "services.audit_log",
    "services.runtimes",
    "services.runtimes.claw_runtime",
    "services.runtimes.claw_skill_adapter",
    "services.runtimes.claw_job_store",
    "services.lead_gen.parallel_icp_researcher",
    "services.lead_gen.parallel_email_personaliser",
    "services.budget_guard",
    "services.lead_gen",
    "business_dna_schema",
    "business_dna_schema.schema",
    "hermes_constants",
    "agent.employees",
    "keyring",
    "keyring.backends",
    "keyring.backends.Windows",
    "keyring.backends.macOS",
    "keyring.backends.SecretService",
]

# Collect heavy subtrees
from PyInstaller.utils.hooks import collect_submodules  # noqa: E402

hiddenimports += collect_submodules("app")
hiddenimports += collect_submodules("services")
hiddenimports += collect_submodules("app.api")

a = Analysis(
    [str(backend_dir / "run_standalone.py")],
    pathex=[str(repo_root), str(backend_dir)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="luminara-backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
