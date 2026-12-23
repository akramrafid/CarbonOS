#!/bin/sh
# Pin the demonstration files after an intended change. The service refuses to start a demo when a file differs.
cd "$(dirname "$0")/../../inference/esg_rag/demo_fixture" && shasum -a 256 fixture.json expected_totals.json bill_profiles.yaml bills/*.pdf bills/*.jpg > SHA256SUMS
