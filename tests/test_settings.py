"""The Settings button on the radar. Made-up data, no network."""
from unittest.mock import patch

from custom_components.sky_above.const import CONF_NOTIFY, CONF_POLICE, CONF_RECEIVER

from .test_integration import add

NEW = {"notify": ["notify.phone"], "categories": ["Coastguard"], "police": "UKP", "ambulance": "", "url": "", "receiver": ""}


async def ask(client, what, **more):
    await client.send_json_auto_id({"type": f"sky_above/settings/{what}", **more})
    return await client.receive_json()


async def test_read_and_save(hass, sky, hass_ws_client):
    entry = await add(hass)
    client = await hass_ws_client(hass)
    got = (await ask(client, "get"))["result"]
    assert set(got) == {"options", "phones", "categories"} and "Coastguard" in got["categories"]
    assert (await ask(client, "set", options=NEW))["result"] == {"errors": {}}
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.options[CONF_NOTIFY] == ["notify.phone"] and entry.options[CONF_POLICE] == "UKP"
    assert entry.options["url"] == "/sky-above/radar"


async def test_bad_values_are_not_saved(hass, sky, hass_ws_client):
    entry = await add(hass)
    before = dict(entry.options)
    client = await hass_ws_client(hass)
    with patch("custom_components.sky_above.radar.read_receiver", side_effect=OSError):
        bad = await ask(client, "set", options={**NEW, "police": "no spaces!", "receiver": "192.168.1.9:80"})
    assert bad["result"]["errors"] == {CONF_POLICE: "bad_callsign", CONF_RECEIVER: "no_receiver"}
    assert not (await ask(client, "set", options={**NEW, "notify": ["light.kitchen"]}))["success"]
    assert dict(entry.options) == before


async def test_only_admins(hass, sky, hass_ws_client, hass_read_only_access_token):
    await add(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for what, more in (("get", {}), ("set", {"options": NEW})):
        answer = await ask(client, what, **more)
        assert not answer["success"] and answer["error"]["code"] == "unauthorized"
