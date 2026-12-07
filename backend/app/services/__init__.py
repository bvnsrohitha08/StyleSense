"""Shared backend services package.

Import concrete services directly from their submodules (e.g.,
``app.services.database_service`` and ``app.services.user_context_service``)
to avoid eager cross-layer imports during module initialization.
"""
