#!/usr/bin/env python3
"""Sync Proxmox, TrueNAS and Kubernetes inventory into NetBox.

Idempotent: objects are looked up by natural key before creation. Objects
managed here are tagged netbox-sync. Errors on one source do not stop others.
No secret is logged.
"""
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

NB_URL = os.environ.get("NETBOX_URL", "http://netbox.netbox.svc.cluster.local").rstrip("/")
NB_TOKEN = os.environ["NETBOX_TOKEN"]
PVE_URL = os.environ.get("PROXMOX_URL", "").rstrip("/")
PVE_TOKEN_ID = os.environ.get("PROXMOX_TOKEN_ID", "")
PVE_TOKEN_SECRET = os.environ.get("PROXMOX_TOKEN_SECRET", "")
PVE_VERIFY = os.environ.get("PROXMOX_VERIFY_TLS", "false").lower() == "true"
TN_URL = os.environ.get("TRUENAS_URL", "").rstrip("/")
TN_KEY = os.environ.get("TRUENAS_API_KEY", "")
TN_VERIFY = os.environ.get("TRUENAS_VERIFY_TLS", "false").lower() == "true"
K8S_URL = "https://kubernetes.default.svc"
K8S_TOKEN = open("/var/run/secrets/kubernetes.io/serviceaccount/token", encoding="utf-8").read().strip()
K8S_CA = "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt"
K8S_CTX = ssl.create_default_context(cafile=K8S_CA)

TAG_IDS = {}


def request_json(url, headers=None, method="GET", body=None, verify=True, timeout=25, context=None):
    ctx = context or (None if verify else ssl._create_unverified_context())
    data = None
    if body is not None:
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode(errors="replace")
        print(f"HTTP {exc.code} {url}: {raw[:300]}", flush=True)
        return exc.code, None
    except Exception as exc:
        print(f"ERR {url}: {type(exc).__name__}: {exc}", flush=True)
        return 0, None


def nb_headers():
    return {
        "Authorization": f"Bearer {NB_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


def nb(method, path, body=None):
    status, data = request_json(NB_URL + path, headers=nb_headers(), method=method, body=body)
    if status not in (200, 201, 204):
        raise RuntimeError(f"NetBox {method} {path} -> {status}")
    return data


def nb_list(path, params):
    query = urllib.parse.urlencode(params)
    data = nb("GET", f"{path}?{query}")
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return data or []


def upsert(path, lookup, payload):
    found = nb_list(path, lookup)
    if found:
        obj = found[0]
        # Only update objects we manage; do not touch manual objects.
        managed = any(t.get("id") == TAG_IDS.get("netbox-sync") for t in (obj.get("tags") or []))
        if managed:
            nb("PATCH", f"{path}{obj['id']}/", payload)
        return obj
    return nb("POST", path, payload)


def ensure_tag(name):
    found = nb_list("/api/extras/tags/", {"slug": name})
    if found:
        return found[0]["id"]
    obj = nb("POST", "/api/extras/tags/", {
        "name": name, "slug": name, "color": "9e9e9e",
    })
    return obj["id"]


def tag_payload(*extra):
    return [TAG_IDS["netbox-sync"]] + [TAG_IDS[name] for name in extra if name in TAG_IDS]


def ensure_site():
    return upsert("/api/dcim/sites/", {"slug": "home"}, {
        "name": "Home",
        "slug": "home",
        "status": "active",
        "description": "Maison / lab",
        "tags": tag_payload(),
    })


def ensure_manufacturer(name, slug):
    return upsert("/api/dcim/manufacturers/", {"slug": slug}, {
        "name": name, "slug": slug, "tags": tag_payload(),
    })


def ensure_role(name, slug):
    return upsert("/api/dcim/device-roles/", {"slug": slug}, {
        "name": name, "slug": slug, "color": "9e9e9e", "tags": tag_payload(),
    })


def ensure_device_type(manufacturer_id, model, slug):
    return upsert("/api/dcim/device-types/", {"slug": slug}, {
        "manufacturer": manufacturer_id,
        "model": model,
        "slug": slug,
        "tags": tag_payload(),
    })


def ensure_cluster_type(name, slug):
    return upsert("/api/virtualization/cluster-types/", {"slug": slug}, {
        "name": name, "slug": slug, "tags": tag_payload(),
    })


def ensure_cluster(name, type_id, site_id):
    return upsert("/api/virtualization/clusters/", {"name": name}, {
        "name": name,
        "type": type_id,
        "site": site_id,
        "status": "active",
        "tags": tag_payload(),
    })


def ensure_device(name, device_type_id, role_id, site_id, description, extra_tags=None):
    return upsert("/api/dcim/devices/", {"name": name}, {
        "name": name,
        "device_type": device_type_id,
        "role": role_id,
        "site": site_id,
        "status": "active",
        "description": description,
        "tags": tag_payload(*(extra_tags or [])),
    })


def ensure_interface(device_id, name, iface_type="1000base-t"):
    return upsert("/api/dcim/interfaces/", {"device_id": device_id, "name": name}, {
        "device": device_id,
        "name": name,
        "type": iface_type,
        "enabled": True,
        "tags": tag_payload(),
    })


def ensure_ip(address, description, dns_name="", role="", assigned_object_type=None, assigned_object_id=None, extra_tags=None):
    payload = {
        "address": address,
        "status": "active",
        "description": description,
        "dns_name": dns_name,
        "tags": tag_payload(*(extra_tags or [])),
    }
    if role:
        payload["role"] = role
    if assigned_object_type and assigned_object_id:
        payload["assigned_object_type"] = assigned_object_type
        payload["assigned_object_id"] = assigned_object_id
    return upsert("/api/ipam/ip-addresses/", {"address": address}, payload)


def ensure_vm(name, cluster_id, status="active", vcpus=None, memory=None, disk=None, description=""):
    payload = {
        "name": name,
        "cluster": cluster_id,
        "status": status,
        "description": description,
        "tags": tag_payload(),
    }
    if vcpus:
        payload["vcpus"] = vcpus
    if memory:
        payload["memory"] = memory
    if disk:
        payload["disk"] = disk
    return upsert("/api/virtualization/virtual-machines/", {"name": name}, payload)


def ensure_service(name, vm_id, ports, protocol, description, ip_ids=None, extra_tags=None, device_id=None):
    payload = {
        "name": name,
        "ports": sorted(set(int(p) for p in ports if p)),
        "protocol": protocol,
        "description": description,
        "ipaddresses": ip_ids or [],
        "tags": tag_payload(*(extra_tags or [])),
    }
    if vm_id:
        payload["parent_object_type"] = "virtualization.virtualmachine"
        payload["parent_object_id"] = vm_id
    elif device_id:
        payload["parent_object_type"] = "dcim.device"
        payload["parent_object_id"] = device_id
    else:
        raise ValueError("service requires vm_id or device_id")
    # Les noms des services crees ici sont uniques (ns/svc, ingress/host, nfs).
    return upsert("/api/ipam/services/", {"name": name}, payload)


def k8s(path):
    return request_json(K8S_URL + path, headers={
        "Authorization": f"Bearer {K8S_TOKEN}",
        "Accept": "application/json",
    }, context=K8S_CTX)[1]


def k8s_items(path):
    data = k8s(path)
    return (data or {}).get("items", [])


def main():
    print("netbox-sync starting", flush=True)
    for tag in ("netbox-sync", "proxmox", "k8s", "truenas", "cilium-lb", "ingress"):
        TAG_IDS[tag] = ensure_tag(tag)
    site = ensure_site()
    site_id = site["id"]
    prefix = upsert("/api/ipam/prefixes/", {"prefix": "192.168.1.0/24"}, {
        "prefix": "192.168.1.0/24",
        "status": "active",
        "site": site_id,
        "description": "LAN maison",
        "tags": tag_payload(),
    })
    print(f"site={site_id} prefix={prefix['id']}", flush=True)

    pve_mfr = ensure_manufacturer("Proxmox", "proxmox")
    talos_mfr = ensure_manufacturer("Sidero Labs", "sidero-labs")
    tn_mfr = ensure_manufacturer("iXsystems", "ixsystems")
    hypervisor = ensure_role("Hypervisor", "hypervisor")
    k8s_node_role = ensure_role("Kubernetes Node", "kubernetes-node")
    nas_role = ensure_role("NAS", "nas")
    pve_type = ensure_device_type(pve_mfr["id"], "Proxmox VE Node", "proxmox-ve-node")
    talos_type = ensure_device_type(talos_mfr["id"], "Talos Node", "talos-node")
    tn_type = ensure_device_type(tn_mfr["id"], "TrueNAS SCALE", "truenas-scale")

    # Proxmox
    pve_host = urllib.parse.urlparse(PVE_URL).hostname or ""
    if PVE_URL:
        status, nodes = request_json(
            f"{PVE_URL}/api2/json/nodes",
            headers={"Authorization": f"PVEAPIToken={PVE_TOKEN_ID}={PVE_TOKEN_SECRET}"},
            verify=PVE_VERIFY,
        )
        if status == 200 and nodes:
            for node in nodes.get("data", []):
                name = node.get("node")
                if not name:
                    continue
                dev = ensure_device(name, pve_type["id"], hypervisor["id"], site_id, "Nœud Proxmox VE")
                if pve_host and name == "pve":
                    iface = ensure_interface(dev["id"], "vmbr0", "bridge")
                    ensure_ip(f"{pve_host}/24", "Proxmox VE management", assigned_object_type="dcim.interface", assigned_object_id=iface["id"], extra_tags=["proxmox"])
            print("proxmox nodes synced", flush=True)

        status, resources = request_json(
            f"{PVE_URL}/api2/json/cluster/resources?type=vm",
            headers={"Authorization": f"PVEAPIToken={PVE_TOKEN_ID}={PVE_TOKEN_SECRET}"},
            verify=PVE_VERIFY,
        )
        if status == 200 and resources:
            pve_cluster = ensure_cluster("proxmox", ensure_cluster_type("Proxmox VE", "proxmox")["id"], site_id)
            for vm in resources.get("data", []):
                name = vm.get("name") or f"{vm.get('type')}-{vm.get('vmid')}"
                state = "active" if vm.get("status") == "running" else "offline"
                ensure_vm(
                    name,
                    pve_cluster["id"],
                    state,
                    vm.get("maxcpu"),
                    int((vm.get("maxmem") or 0) / 1024 / 1024) or None,
                    int((vm.get("maxdisk") or 0) / 1024 / 1024 / 1024) or None,
                    f"{vm.get('type')} {vm.get('vmid')} sur {vm.get('node')}",
                )
            print(f"proxmox vms synced: {len(resources.get('data', []))}", flush=True)

    # TrueNAS (device always; API data if authorized)
    tn_host = urllib.parse.urlparse(TN_URL).hostname or ""
    if tn_host:
        tn = ensure_device("truenas", tn_type["id"], nas_role["id"], site_id, "TrueNAS SCALE")
        iface = ensure_interface(tn["id"], "eth0", "1000base-t")
        ensure_ip(f"{tn_host}/24", "TrueNAS management", assigned_object_type="dcim.interface", assigned_object_id=iface["id"], extra_tags=["truenas"])
        if TN_KEY:
            status, info = request_json(
                f"{TN_URL}/api/v2.0/system/info",
                headers={"Authorization": f"Bearer {TN_KEY}"},
                verify=TN_VERIFY,
            )
            if status == 200 and info:
                status, shares = request_json(
                    f"{TN_URL}/api/v2.0/sharing/nfs",
                    headers={"Authorization": f"Bearer {TN_KEY}"},
                    verify=TN_VERIFY,
                )
                paths = []
                if status == 200 and shares:
                    paths = [s.get("path", "") for s in shares if s.get("path")]
                ensure_service(
                    "nfs",
                    None,
                    [2049],
                    "tcp",
                    "TrueNAS NFS: " + ", ".join(paths[:10]),
                    extra_tags=["truenas"],
                    device_id=tn["id"],
                )
                print("truenas API synced", flush=True)
            else:
                print(f"truenas API unavailable (status={status}); device only", flush=True)

    # Kubernetes cluster and nodes
    k8s_cluster_type = ensure_cluster_type("Kubernetes", "kubernetes")
    k8s_cluster = ensure_cluster("streamixs-prod", k8s_cluster_type["id"], site_id)
    k8s_vm = ensure_vm("streamixs-prod", k8s_cluster["id"], "active", description="Cluster Kubernetes Talos")
    for node in k8s_items("/api/v1/nodes"):
        name = node["metadata"]["name"]
        internal = ""
        for addr in node.get("status", {}).get("addresses", []):
            if addr.get("type") == "InternalIP":
                internal = addr.get("address", "")
                break
        dev = ensure_device(name, talos_type["id"], k8s_node_role["id"], site_id, f"Kubernetes node {node.get('status',{}).get('nodeInfo',{}).get('kubeletVersion','')}", ["k8s"])
        if internal:
            iface = ensure_interface(dev["id"], "eth0", "1000base-t")
            ensure_ip(f"{internal}/24", "Kubernetes node", assigned_object_type="dcim.interface", assigned_object_id=iface["id"], extra_tags=["k8s"])
    print("k8s nodes synced", flush=True)

    services = [s for s in k8s_items("/api/v1/services") if s.get("spec", {}).get("type") == "LoadBalancer"]
    lb_by_key = {}
    for svc in services:
        ns = svc["metadata"]["namespace"]
        name = svc["metadata"]["name"]
        ingress = svc.get("status", {}).get("loadBalancer", {}).get("ingress", [])
        if not ingress:
            continue
        ip = ingress[0].get("ip")
        if not ip:
            continue
        lb_by_key[(ns, name)] = ip
        ip_obj = ensure_ip(f"{ip}/32", f"Kubernetes service {ns}/{name}", role="vip", extra_tags=["k8s", "cilium-lb"])
        ports = [p.get("port") for p in svc.get("spec", {}).get("ports", []) if p.get("port")]
        ensure_service(f"{ns}/{name}", k8s_vm["id"], ports or [80], "tcp", "Kubernetes LoadBalancer", [ip_obj["id"]], ["k8s"])
    print(f"k8s loadbalancers synced: {len(lb_by_key)}", flush=True)

    # IngressRoutes: host -> service, linked to the LB IP when known.
    for ir in k8s_items("/apis/traefik.io/v1alpha1/ingressroutes"):
        ns = ir["metadata"]["namespace"]
        name = ir["metadata"]["name"]
        route_list = ir.get("spec", {}).get("routes", []) or []
        for route in route_list:
            match = route.get("match", "")
            hosts = re.findall(r"Host\(`([^`]+)`\)", match)
            svc_names = [s.get("name") for s in route.get("services", []) or [] if s.get("name")]
            svc_name = svc_names[0] if svc_names else ""
            # Toute IngressRoute publique passe par le service Traefik.
            ip = lb_by_key.get((ns, svc_name)) or lb_by_key.get(("traefik", "traefik"), "")
            ip_ids = []
            if ip:
                ip_obj = ensure_ip(f"{ip}/32", f"Kubernetes service {ns}/{svc_name}", role="vip", extra_tags=["k8s", "cilium-lb"])
                ip_ids = [ip_obj["id"]]
                for host in hosts:
                    cur = nb_list("/api/ipam/ip-addresses/", {"address": f"{ip}/32"})
                    if cur:
                        nb("PATCH", f"/api/ipam/ip-addresses/{cur[0]['id']}/", {"dns_name": host})
            for host in hosts:
                ensure_service(f"ingress/{host}", k8s_vm["id"], [443], "tcp", f"{host} -> {ns}/{svc_name or name}", ip_ids, ["k8s", "ingress"])
    print("k8s ingressroutes synced", flush=True)
    print("netbox-sync done", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FATAL: {type(exc).__name__}: {exc}", flush=True)
        sys.exit(1)
