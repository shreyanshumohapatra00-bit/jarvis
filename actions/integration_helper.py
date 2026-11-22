from actions.upgrade_suite import integration_helper, tool
TOOL=tool("authorized_integration_helper", "Open WhatsApp/email drafts for manual review, or report setup requirements for unsupported account integrations. Never sends messages.", {"service":{"type":"STRING"},"action":{"type":"STRING","description":"draft"},"text":{"type":"STRING"}}, ["service","action"], integration_helper)
