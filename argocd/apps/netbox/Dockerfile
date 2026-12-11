FROM netboxcommunity/netbox:v4.7.7

LABEL org.opencontainers.image.source="https://github.com/streamixs/cluster"

COPY plugin_requirements.txt /opt/netbox/plugin_requirements.txt
RUN uv pip install --python /opt/netbox/venv/bin/python --no-cache \
        -r /opt/netbox/plugin_requirements.txt \
    && /opt/netbox/venv/bin/python -c "import netbox_kea"
