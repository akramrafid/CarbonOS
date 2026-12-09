"""Keep dMRV contract tests offline and deterministic.

inference/esg_rag/config.py loads inference/.env into os.environ when imported, so on a developer machine with
Copernicus or Earth Engine credentials, any earlier test import sends these tests to live services, where their fixed
expectations ("simulated", "stac_live") cannot hold. CI has no such credentials. Call offline_eo() in setUp.
"""
import os
from unittest import mock

LIVE_EO_ENV = ("COPERNICUS_USERNAME", "COPERNICUS_PASSWORD")


def offline_eo(testcase, engine):
    """Hide live Earth-observation credentials from one SatelliteEngine for the duration of a test."""
    patchers = (
        mock.patch.dict(os.environ, {key: "" for key in LIVE_EO_ENV}),
        mock.patch.object(engine.copernicus_client, "username", ""),
        mock.patch.object(engine.copernicus_client, "password", ""),
        mock.patch.object(engine, "ee_initialized", False),
    )
    for patcher in patchers:
        patcher.start()
        testcase.addCleanup(patcher.stop)
