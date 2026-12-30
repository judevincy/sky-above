"""Moving over from the older file-based version."""
from pathlib import Path
import pytest
from homeassistant import config_entries
from homeassistant.core import CoreState
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from custom_components.sky_above import legacy
from custom_components.sky_above.const import DOMAIN, OLD_PACKAGE

OLD = (Path(__file__).parent / "old_package.yaml").read_text()


@pytest.fixture
def old(hass, config_dir):
    """The older version, installed and running with the user's own settings."""
    file = Path(hass.config.path(OLD_PACKAGE))
    file.parent.mkdir(parents=True)
    file.write_text(OLD)
    reg = er.async_get(hass)
    for uid, (domain, platform) in legacy.OLD_ENTITIES.items():
        e = reg.async_get_or_create(domain, platform, uid)
        hass.states.async_set(e.entity_id, "1")
    for uid, alert in legacy.OLD_AUTOMATIONS.items():
        e = reg.async_get_or_create("automation", "automation", uid)
        hass.states.async_set(e.entity_id, "off" if alert == "emergency" else "on")
    reg.async_get_or_create("input_number", "input_number", "sky_above_alert_miles",
                            suggested_object_id="sky_above_alert_miles")
    hass.states.async_set("input_number.sky_above_alert_miles", "7.0")
    hass.states.async_set("input_number.sky_above_radius", "30")
    hass.states.async_set("input_boolean.sky_above_notable_alerts", "on")
    return file


async def start(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})


async def finish(hass, flow, **over):
    data = {k.schema: k.default() for k in flow["data_schema"].schema} | over
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
    await hass.async_block_till_done(wait_background_tasks=True)
    return done["result"]


async def test_whole_switch(hass, old, sky):
    reg = er.async_get(hass)
    names = {uid: reg.async_get_entity_id(d, p, uid) for uid, (d, p) in legacy.OLD_ENTITIES.items()}
    flow = await start(hass)
    assert flow["step_id"] == "switch"
    entry = await finish(hass, flow)
    assert entry.data["radius"] == 30 and entry.data["alert_miles"] == 7
    assert entry.data["alerts"] == {"police_military": True, "emergency": False, "notable": True}
    assert entry.options["notify"] == ["notify.my_phones"]
    # renamed, never deleted, and the older version carries on alone until the restart
    assert not old.exists() and (old.parent / (old.name + ".disabled")).read_text() == OLD
    assert entry.state is config_entries.ConfigEntryState.LOADED and entry.runtime_data is None and not sky.calls
    # the settings screen and the actions cope with the wait
    options = await hass.config_entries.options.async_init(entry.entry_id)
    assert options["type"] == "form"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "untrack", {"kind": "flight", "id": "BAW1"}, blocking=True)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "old_version")
    assert issue.is_fixable and issue.translation_key == "restart"

    # after the restart nothing of the older version is loaded
    for entity_id in list(hass.states.async_entity_ids()):
        hass.states.async_remove(entity_id)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    for uid, (domain, platform) in legacy.OLD_ENTITIES.items():
        assert reg.async_get_entity_id(domain, DOMAIN, uid) == names[uid]
        assert reg.async_get_entity_id(domain, platform, uid) is None
    assert not [e for e in reg.entities.values() if e.platform in ("automation", "input_number")]
    assert ir.async_get(hass).async_get_issue(DOMAIN, "old_version") is None
    assert sky.calls


async def test_restart_button_restarts(hass):
    from pytest_homeassistant_custom_component.common import async_mock_service
    from custom_components.sky_above.repairs import async_create_fix_flow
    calls = async_mock_service(hass, "homeassistant", "restart")
    flow = await async_create_fix_flow(hass, "old_version", None)
    flow.hass = hass
    assert (await flow.async_step_init())["type"] == "form" and not calls
    await flow.async_step_confirm({})
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_saying_no_leaves_the_file_alone(hass, old, sky):
    entry = await finish(hass, await start(hass), switch_old=False)
    assert old.read_text() == OLD and not sky.calls
    assert entry.state is config_entries.ConfigEntryState.LOADED and entry.runtime_data is None


async def test_file_with_other_content_is_never_touched(hass, old, sky):
    mixed = OLD.replace("\ninput_boolean:\n", "\ninput_boolean:\n  my_own:\n    name: Mine\n", 1)
    assert mixed != OLD
    old.write_text(mixed)
    flow = await start(hass)
    assert flow["step_id"] == "switch_by_hand" and "my_own" in flow["description_placeholders"]["extras"]
    await finish(hass, flow)
    assert old.read_text() == mixed and not sky.calls
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "old_version").is_fixable


async def test_waits_while_home_assistant_is_starting(hass, old):
    for entity_id in list(hass.states.async_entity_ids()):
        hass.states.async_remove(entity_id)
    assert not legacy.is_active(hass)
    hass.set_state(CoreState.starting)
    assert legacy.may_still_load(hass)
    hass.set_state(CoreState.running)
    assert not legacy.may_still_load(hass)
