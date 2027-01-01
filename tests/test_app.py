"""Run every Dash callback once with the default values of its inputs, and load every page."""
import json
import sys
from pathlib import Path

import plotly
import pytest

ROOT = Path(__file__).resolve().parent.parent

PAGES = [
    "/",
    "/census-2020-retrofit",
    "/electoral-college-intro",
    "/explanation-of-groupings",
    "/sources-notes",
    "/voter-weight-calculation",
    "/voter-weight-conclusions",
    "/voter-weight-electoral-college-bias-intro",
    "/voter-weight-electoral-college-bias-page1",
    "/voter-weight-electoral-college-bias-page2",
    "/voter-weight-electoral-college-bias-page3",
    "/voter-weight-electoral-college-bias-page4",
    "/voter-weight-figure-vault",
    "/voter-weight-results",
    "/voter-weight-timeline-visualization",
]


@pytest.fixture(scope="module")
def app():
    # the app reads its data files relative to the working directory
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(ROOT)
        patch.setattr(sys, "path", [str(ROOT)] + sys.path)
        import dash_app
        yield dash_app.app


def default_props(app):
    props = {}

    def walk(node):
        if isinstance(node, dict):
            own = node.get("props")
            if isinstance(own, dict) and own.get("id"):
                props.setdefault(own["id"], own)
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(json.loads(json.dumps(app.validation_layout, cls=plotly.utils.PlotlyJSONEncoder)))
    return props


def run_callback(client, dependency, props, **overrides):
    def values(items):
        return [
            {**item, "value": overrides.get(item["id"], props.get(item["id"], {}).get(item["property"]))}
            for item in items
        ]

    output = dependency["output"]
    outputs = [dict(zip(("id", "property"), part.rsplit(".", 1))) for part in output.strip(".").split("...")]
    return client.post("/_dash-update-component", json={
        "output": output,
        "outputs": outputs if output.startswith("..") else outputs[0],
        "inputs": values(dependency["inputs"]),
        "state": values(dependency.get("state", [])),
        "changedPropIds": ["{id}.{property}".format(**dependency["inputs"][0])],
    })


def test_every_callback_runs_with_default_inputs(app):
    client = app.server.test_client()
    props = default_props(app)
    dependencies = client.get("/_dash-dependencies").get_json()
    assert dependencies
    failed = [d["output"] for d in dependencies if run_callback(client, d, props).status_code != 200]
    assert failed == []


def test_every_page_loads(app):
    client = app.server.test_client()
    router = next(d for d in client.get("/_dash-dependencies").get_json() if d["output"] == "page-content.children")
    for page in PAGES:
        assert run_callback(client, router, {}, url=page).status_code == 200, page


def test_year_callbacks_run_for_the_latest_election(app):
    from metadata import YEAR_N

    client = app.server.test_client()
    props = default_props(app)
    for dependency in client.get("/_dash-dependencies").get_json():
        # sliders with a fractional maximum belong to the 2020 census article, not to an election year
        years = {i["id"]: YEAR_N for i in dependency["inputs"] if props.get(i["id"], {}).get("max") == YEAR_N}
        if years:
            assert run_callback(client, dependency, props, **years).status_code == 200, dependency["output"]
