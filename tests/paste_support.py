import json


def paste_settings(text):
    block, = text.split("```json\n")[1:]
    return json.loads(block.split("\n```")[0])


def check_sandbox(case, text):
    settings = paste_settings(text)
    case.assertEqual(settings["sandbox"], {"enabled": True, "failIfUnavailable": True,
                                           "allowUnsandboxedCommands": False,
                                           "filesystem": {"denyRead": ["~/**/.env"]}})
    return settings
