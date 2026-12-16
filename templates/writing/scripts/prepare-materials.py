#!/usr/bin/env python3
"""Prepare authorized references or list sites. Never uploads or deletes user files."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath
import shlex
import tempfile
import urllib.error
import urllib.parse
import urllib.request

MAX_BYTES = 100 * 1024 * 1024


class PreparationError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise PreparationError("Redirect refused; check your configured API address.")


def safe_path(root, relative):
    parts = PurePosixPath(relative).parts
    if (not parts or PurePosixPath(relative).is_absolute()
            or any(p in (".", "..") for p in parts) or "\\" in relative):
        raise PreparationError("Unsafe material path.")
    target = root
    for part in parts:
        target = target / part
        if target.is_symlink():
            raise PreparationError("Symlinks are not allowed in the material workspace.")
    return target


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            value.update(block)
    return value.hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False) as stream:
            temporary = stream.name
            json.dump(value, stream, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def environment(skill_root):
    result = {}
    env_file = skill_root / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key in ("SEENICAL_ADMIN_TOKEN", "SEENICAL_APP_ID", "SEENICAL_API_BASE"):
                parts = shlex.split(value)
                if len(parts) == 1:
                    result[key] = parts[0]
    result.update(os.environ)
    return result


def missing_token_message(skill_root):
    env_file = skill_root / ".env"
    example = skill_root / ".env.example"
    if env_file.exists():
        setup = "2. 用文本编辑器打开现有文件，不要覆盖整个文件 / Edit the existing file without replacing it: " + str(env_file)
    elif example.is_file():
        setup = ("2. 复制模板 / Copy: " + str(example) +
                 "\n   到 / To: " + str(env_file) + "\n   然后用文本编辑器打开 / Then open it in a text editor.")
    else:
        setup = "2. 用文本编辑器创建文件 / Create this file in a text editor: " + str(env_file)
    return ("查询站点、下载或更新资料需要有效的 Seenical API Token / A valid Seenical API Token is required to list sites, download or refresh materials.\n"
            "1. 在 Seenical 技能中心 → 鉴权中生成并复制 Token / Generate and copy a Token in Seenical Skill Center → Authentication.\n"
            + setup + "\n"
            "3. 填写 SEENICAL_ADMIN_TOKEN，其他配置保持不变 / Set SEENICAL_ADMIN_TOKEN; leave other settings unchanged.\n"
            "   已设置的运行时环境变量优先；若其中留空或仍是占位值，也需修正 / Process environment variables take precedence; correct empty or placeholder values there too.\n"
            "4. 保存后回复“继续”，重试原命令，不自动添加 --refresh / Save and reply 'continue' to retry the same command, without adding --refresh.\n"
            "请勿将 Token 发到聊天、输出或上传凭据文件 / Do not send the Token in chat, print credentials or upload the credential file.")


class Api:
    def __init__(self, base, token, app_id):
        parsed = urllib.parse.urlsplit(base)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username
                or parsed.password or parsed.query or parsed.fragment):
            raise PreparationError("SEENICAL_API_BASE must be an HTTPS API address.")
        self.base = base.rstrip("/")
        self.headers = {"access-token": token, "app_id": app_id, "Content-Type": "application/json"}
        self.opener = urllib.request.build_opener(NoRedirect)

    def call(self, path, data=None):
        body = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(self.base + path, body, self.headers)
        with self.opener.open(req, timeout=60) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            raise PreparationError("Response is too large.")
        payload = json.loads(raw)
        if payload.get("code") != 200 or not isinstance(payload.get("data"), dict):
            # Raw server errors may contain internal data. Do not print them.
            raise PreparationError("Request failed. Check access, App and conversation availability.")
        return payload["data"]

    def list_sites(self):
        sites = self.call("/app/grow_ai/get_site_list").get("list")
        if not isinstance(sites, list) or not all(isinstance(site, dict) for site in sites):
            raise PreparationError("Unexpected site list.")
        fields = ("site_id", "name", "github_base_branch", "github_base_dir", "language",
                  "site_ready_languages", "commit_type", "published_release", "deploy_result", "deploy_stage")
        result = []
        for site in sites:
            item = {key: site[key] for key in fields if key in site}
            for key in ("github_url", "site_url", "custom_site_url"):
                url = site.get(key)
                if isinstance(url, str):
                    parsed = urllib.parse.urlsplit(url)
                    if (parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username
                            and not parsed.password and not parsed.query and not parsed.fragment):
                        item[key] = url
            result.append(item)
        return result

    def download(self, ticket, target):
        relative = ticket.get("download_url", "")
        if not relative.startswith("/app/download_embedding_doc_by_token?") or "#" in relative:
            raise PreparationError("Unexpected download ticket.")
        size = int(ticket["content_length"])
        if size < 0 or size > MAX_BYTES:
            raise PreparationError("File exceeds the local downloader's 100 MiB limit.")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            # Ticket is single use. Do not forward the API Token to file downloads.
            with self.opener.open(self.base + relative, timeout=120) as response:
                if not response.headers.get("Content-Disposition", "").lower().startswith("attachment"):
                    raise PreparationError("Expected a file, received a non-download response.")
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                    temporary = stream.name
                    received = 0
                    for block in iter(lambda: response.read(65536), b""):
                        received += len(block)
                        if received > size:
                            raise PreparationError("Download size does not match the original.")
                        stream.write(block)
                if received != size:
                    raise PreparationError("Incomplete file download.")
            os.replace(temporary, target)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)


def workspace_identity(config):
    return {"schema_version": 2, "source": "seenical", "app_id": config["app_id"],
            "skill_id": skill_id(config),
            "seenical_session_id": config["seenical_session_id"], "task_id": config.get("task_id", ""),
            "modules": {"materials": "manifest.json"}}


def skill_id(config):
    value = config.get("skill_id")
    if not isinstance(value, str) or not re.fullmatch(r"writing-[1-9][0-9]{0,18}", value):
        raise PreparationError("Missing or invalid writing Skill ID. Download the Skill again from Console.")
    return value


def default_workspace(config):
    return Path.home() / ".seenical" / "materials" / skill_id(config)


def validate_manifest(manifest, config, root, source="seenical"):
    if (not isinstance(manifest, dict) or manifest.get("schema_version") != 2
            or manifest.get("source") != source
            or manifest.get("skill_id") != skill_id(config)
            or (source == "seenical" and manifest.get("app_id") != config["app_id"])
            or manifest.get("seenical_session_id") != config["seenical_session_id"]
            or (source == "seenical" and str(manifest.get("task_id") or "") != str(config.get("task_id") or ""))):
        raise PreparationError("Material manifest does not match this Skill. Choose its own workspace.")
    documents = manifest.get("documents")
    if not isinstance(documents, list) or len(documents) > 2000:
        raise PreparationError("Invalid material manifest. Prepare a separate workspace with --refresh.")
    paths = set()
    for doc in documents:
        relative = doc.get("path") if isinstance(doc, dict) else None
        if (not isinstance(relative, str)
                or not relative.startswith(("conversation/", "knowledge-bases/"))
                or relative in paths):
            raise PreparationError("Invalid or duplicate material path. Prepare a separate workspace.")
        safe_path(root, relative)
        paths.add(relative)


def local_manifest(config, root, refresh=False):
    config_path = safe_path(root, "seenical-workspace.json")
    manifest_path = safe_path(root, "manifest.json")
    state_path = safe_path(root, ".seenical-download-state.json")
    if not config_path.exists() and not manifest_path.exists() and not state_path.exists():
        return None
    try:
        identity = json.loads(config_path.read_text(encoding="utf-8"))
        if (not isinstance(identity, dict) or identity.get("source") != "seenical"
                or identity.get("schema_version") != 2
                or identity.get("skill_id") != skill_id(config)
                or identity.get("app_id") != config["app_id"]):
            raise PreparationError("This workspace belongs to another App or Skill. Choose a separate directory.")
        if identity != workspace_identity(config) and not refresh:
            raise PreparationError("Reference source changed. Ask the user to approve --refresh before writing; "
                                   "old materials were not used or downloaded.")
        if state_path.exists():
            manifest = json.loads(state_path.read_text(encoding="utf-8"))
            validate_manifest(manifest, identity, root)
            expected = directory_manifest(manifest)
            public = None
            if manifest_path.exists():
                public = json.loads(manifest_path.read_text(encoding="utf-8"))
                if isinstance(public, dict) and public.get("schema_version") == 2:
                    validate_manifest(public, identity, root)
                elif (not isinstance(public, dict)
                      or {k: v for k, v in public.items() if k != "directories"}
                      != {k: v for k, v in expected.items() if k != "directories"}):
                    raise PreparationError("Material directory identity does not match this workspace. "
                                           "Restore metadata from backup or choose a separate directory.")
            if public != expected:
                # The private record is written first. The public directory view
                # is derived, so an interrupted write needs no download or scan.
                write_json(manifest_path, expected)
                print("Restored material directory configuration from the validated download record.")
        else:
            # Previous downloads can be upgraded offline after file validation.
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(manifest, dict) and manifest.get("schema_version") == 3:
                raise PreparationError("Local download record is missing. Restore it from backup "
                                       "or prepare a separate workspace; nothing was downloaded.")
    except (OSError, ValueError):
        raise PreparationError("Local workspace metadata is missing, unreadable or damaged. "
                               "Restore it from backup or prepare a separate workspace; nothing was downloaded.")
    # A refresh may change the source, but old metadata must still be internally
    # consistent before its hashes can protect existing files from overwrites.
    validate_manifest(manifest, identity, root)
    return manifest


def directory_manifest(manifest):
    knowledge = sorted({"/".join(doc["path"].split("/")[:2])
                        for doc in manifest["documents"] if doc["path"].startswith("knowledge-bases/")})
    return {"schema_version": 3, "source": "seenical",
            "skill_id": manifest["skill_id"], "seenical_session_id": manifest["seenical_session_id"],
            "directories": [{"path": "conversation", "read_only": False}] +
                           [{"path": path, "read_only": True} for path in knowledge]}


def save_download_record(root, manifest):
    # This private baseline protects local edits and excludes retained historical files.
    # It is not a second reference format for the AI to interpret.
    write_json(safe_path(root, ".seenical-download-state.json"), manifest)
    write_json(safe_path(root, "manifest.json"), directory_manifest(manifest))
    readme = safe_path(root, "README.md")
    old_readme = ("# Seenical reference materials\n\n"
                  "Read manifest.json for this Skill's scope and preparation status.\n"
                  "knowledge-bases is read-only. Local conversation edits are NOT uploaded.\n"
                  "Save generated articles outside materials/. No credentials belong here.\n"
                  "Files absent from the current manifest are not current references; "
                  "this tool never deletes retained local files.\n")
    if not readme.exists() or (readme.is_file() and readme.read_bytes() == old_readme.encode("utf-8")):
        readme.write_text("# Seenical reference materials\n\n"
                          "manifest.json describes this Skill's material directories.\n"
                          "Run the preparation script and use only its listed Reference paths after success.\n"
                          "Hidden download records are managed by the script; do not edit them.\n"
                          "knowledge-bases is read-only. Local conversation edits are NOT uploaded.\n"
                          "Save generated articles outside reference directories. No credentials belong here.\n"
                          "Files not listed by the script are not current references; "
                          "this tool never deletes retained local files.\n", encoding="utf-8")


def show_references(references):
    for target, read_only in references:
        print("Reference (read-only):" if read_only else "Reference:", target)
    print("Use only the listed references for this Skill; keep generated articles outside reference directories.")


def reuse_local(config, root):
    manifest = local_manifest(config, root)
    if manifest is None:
        return None
    failed = 0
    for doc in manifest["documents"]:
        target = safe_path(root, doc["path"])
        expected = doc.get("sha256")
        try:
            if doc.get("local_status") != "ready" or not target.is_file():
                print("Not prepared or missing:", doc["path"])
                failed += 1
            elif (not isinstance(expected, str) or len(expected) != 64
                  or digest(target) != expected):
                print("Locally changed or damaged:", doc["path"])
                failed += 1
        except OSError:
            print("Cannot read local file; check file permissions:", doc["path"])
            failed += 1
    if failed:
        print("Local materials need attention. Preserve local edits first; only with user authorization, "
              "run --refresh to retry missing/failed downloads or prepare a separate workspace. "
              "Modified files are never overwritten. No network requests were made.")
        return 1
    if json.loads(safe_path(root, "manifest.json").read_text(encoding="utf-8")).get("schema_version") == 2:
        save_download_record(root, manifest)
    show_references([(safe_path(root, doc["path"]), doc["path"].startswith("knowledge-bases/"))
                     for doc in manifest["documents"]])
    print("Using {} prepared local references.".format(len(manifest["documents"])))
    return 0


def prepare(api, config, root):
    old = local_manifest(config, root, refresh=True)
    scope = {key: config[key] for key in ("skill_id", "seenical_session_id", "task_id") if config.get(key)}
    manifest = api.call("/app/seenical/writing/materials/manifest", scope)
    validate_manifest(manifest, config, root)
    # No preparation record means existing files are not owned by this downloader.
    # Check all destinations before downloading anything or writing metadata.
    if old is None:
        for doc in manifest["documents"]:
            if safe_path(root, doc["path"]).exists():
                raise PreparationError("Existing path would be overwritten: " + doc["path"] +
                                       ". Preserve it and choose a separate workspace; nothing was downloaded.")
    config_path = safe_path(root, "seenical-workspace.json")
    previous = {doc["path"]: doc for doc in (old or {}).get("documents", [])}
    failed = 0
    for doc in manifest["documents"]:
        relative = doc["path"]
        target = safe_path(root, relative)
        doc["local_status"] = "unavailable"
        prior = previous.get(relative, {})
        if target.exists() and (not target.is_file() or not prior.get("sha256")
                                or digest(target) != prior["sha256"]):
            doc["local_status"] = "local_changes"
            print("Preserved existing or locally changed path:", relative)
            failed += 1
            continue
        if not doc.get("available"):
            failed += 1
            continue
        try:
            request = dict(scope, **{key: doc[key] for key in ("source_type", "source_id", "doc_id")})
            ticket = api.call("/app/seenical/writing/materials/download", request)
            api.download(ticket, target)
            doc["sha256"] = digest(target)
            doc["local_status"] = "ready"
        except (PreparationError, urllib.error.URLError, OSError, ValueError, KeyError):
            # Keep any original file, but never label stale/failed data as current.
            if prior.get("sha256"):
                doc["sha256"] = prior["sha256"]
            doc["local_status"] = "download_failed"
            failed += 1
    write_json(config_path, workspace_identity(config))
    save_download_record(root, manifest)
    print("Materials: {} ready, {} need attention.".format(
        len(manifest["documents"]) - failed, failed))
    if not failed:
        show_references([(safe_path(root, doc["path"]), doc["path"].startswith("knowledge-bases/"))
                         for doc in manifest["documents"]])
    print("Material source: Seenical. GitHub edits may still be syncing; "
          "check Console sync status before claiming these include the latest repository changes.")
    return 1 if failed else 0


def prepare_github(config, root):
    # The user's Git client owns authentication and updating. Never invoke
    # repository scripts/hooks, force checkout, or silently choose another source.
    metadata = json.loads(safe_path(root, "seenical-workspace.json").read_text(encoding="utf-8"))
    if not isinstance(metadata, dict):
        raise PreparationError("Invalid GitHub workspace metadata. Restore the checkout's system manifest.")
    workspace_id = metadata.get("workspace_id")
    if metadata.get("schema_version") != 2 or not isinstance(workspace_id, str) or not workspace_id:
        raise PreparationError("Choose this Skill's version 2 GitHub workspace.")
    modules = metadata.get("modules")
    if not isinstance(modules, dict):
        raise PreparationError("Invalid workspace modules. Restore the checkout's system manifest.")
    locations = []
    for value in modules.values():
        location = value.get("path") if isinstance(value, dict) else None
        if not isinstance(location, str):
            raise PreparationError("Invalid workspace module path.")
        safe_path(root, location)
        locations.append(location)
    if any(a == b or a.startswith(b + "/") or b.startswith(a + "/")
           for i, a in enumerate(locations) for b in locations[i + 1:]):
        raise PreparationError("Workspace modules overlap. Restore the checkout's system manifest.")
    module = modules.get("materials", {})
    expected = skill_id(config) + "/manifest.json"
    partitions = module.get("partitions")
    if module.get("path") != "materials" or not isinstance(partitions, dict) or partitions.get(skill_id(config)) != expected:
        raise PreparationError("This Skill's partition is not synced. Check Console and update the checkout.")
    partition = safe_path(root, "materials/" + skill_id(config))
    manifest = json.loads(safe_path(partition, "manifest.json").read_text(encoding="utf-8"))
    if isinstance(manifest, dict) and manifest.get("schema_version") == 2:
        raise PreparationError("This repository still uses a file list. Sync it in Seenical, then update the checkout.")
    if (not isinstance(manifest, dict) or manifest.get("schema_version") != 3 or manifest.get("source") != "github"
            or manifest.get("workspace_id") != workspace_id
            or manifest.get("skill_id") != skill_id(config)
            or manifest.get("seenical_session_id") != config["seenical_session_id"]):
        raise PreparationError("The GitHub partition does not match this Skill.")
    # A partition belongs to a conversation; binding a LOOP does not change it.
    directories = manifest.get("directories")
    if not isinstance(directories, list) or not directories or len(directories) > 2000:
        raise PreparationError("Invalid material directories. Restore this Skill's directory configuration.")
    paths, references = set(), []
    for directory in directories:
        relative = directory.get("path") if isinstance(directory, dict) else None
        read_only = directory.get("read_only") if isinstance(directory, dict) else None
        if (not isinstance(relative, str) or relative in paths
                or not ((relative == "conversation" and read_only is False)
                        or (re.fullmatch(r"knowledge-bases/[A-Za-z0-9_-]+", relative) and read_only is True))):
            raise PreparationError("Invalid material directory or read-only setting.")
        paths.add(relative)
        folder = safe_path(partition, relative)
        if not folder.exists():
            continue  # Git does not retain empty directories.
        if not folder.is_dir():
            raise PreparationError("Material directory is not a folder: " + relative)
        def walk_error(error):
            raise PreparationError("Cannot read material directory: " + relative) from error
        for current, folders, files in os.walk(folder, followlinks=False, onerror=walk_error):
            folders[:] = sorted(name for name in folders if not name.startswith("."))
            for name in folders + sorted(files):
                if name.startswith("."):
                    continue  # Hidden configuration/credentials are not reference material.
                target = safe_path(partition, (Path(current) / name).relative_to(partition).as_posix())
                if name in folders:
                    continue
                if not target.is_file() or target.stat().st_size > MAX_BYTES:
                    raise PreparationError("Invalid or oversized material file: " + str(target))
                references.append((target, read_only))
                if len(references) > 2000:
                    raise PreparationError("Too many material files in this Skill's directories.")
    if "conversation" not in paths:
        raise PreparationError("Missing conversation material directory configuration.")
    print("Material directories:", partition / "manifest.json")
    show_references(references)
    print("Using {} local reference files; server indexing status is not required.".format(len(references)))
    print("Reusing the explicitly selected local GitHub workspace. Only update when the user asks; "
          "this script does not fetch, overwrite edits, commit or push, or verify remote freshness.")
    return 0


def configured_api(skill_root, config):
    env = environment(skill_root)
    token = env.get("SEENICAL_ADMIN_TOKEN", "")
    if not token or token == "replace-with-admin-token":
        raise PreparationError(missing_token_message(skill_root))
    if env.get("SEENICAL_APP_ID", config["app_id"]) != config["app_id"]:
        raise PreparationError("SEENICAL_APP_ID does not match this downloaded Skill.")
    base = env.get("SEENICAL_API_BASE", config["api_base"])
    if base.rstrip("/") != config["api_base"].rstrip("/"):
        raise PreparationError("SEENICAL_API_BASE does not match this Skill's material source. "
                               "Use the packaged address or download the Skill from the intended service.")
    return Api(base, token, config["app_id"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", help="Override the stable per-Skill directory under ~/.seenical/materials")
    parser.add_argument("--local-repository", action="store_true",
                        help="Use an explicitly selected local GitHub workspace without downloading")
    parser.add_argument("--refresh", action="store_true",
                        help="Download from Seenical only when the user explicitly requests an update")
    parser.add_argument("--list-sites", action="store_true",
                        help="List the current App's sites and deployment status without accessing materials")
    args = parser.parse_args()
    if args.local_repository and args.refresh:
        raise PreparationError("--refresh cannot be combined with --local-repository. "
                               "Update the checkout only through user-authorized Git operations.")
    if args.local_repository and not args.workspace:
        raise PreparationError("--local-repository requires --workspace pointing to the selected checkout.")
    skill_root = Path(__file__).resolve().parent.parent
    config = json.loads((skill_root / "references/material-source.json").read_text(encoding="utf-8"))
    if config.get("source") != "seenical":
        raise PreparationError("Unsupported material source.")
    if args.list_sites:
        if args.refresh or args.local_repository or args.workspace:
            raise PreparationError("Use --list-sites without material options.")
        print(json.dumps(configured_api(skill_root, config).list_sites(), ensure_ascii=False))
        return 0
    root = (Path(args.workspace).expanduser() if args.workspace else default_workspace(config)).absolute()
    if any(path.is_symlink() for path in (root, *root.parents)):
        raise PreparationError("Choose a workspace without symlink parents.")
    print("Workspace:", root)
    if args.local_repository:
        return prepare_github(config, root)
    print("Material directories:", root / "manifest.json")
    if not args.refresh:
        reused = reuse_local(config, root)
        if reused is not None:
            return reused
    else:
        local_manifest(config, root, refresh=True)
    api = configured_api(skill_root, config)
    root.mkdir(parents=True, exist_ok=True)
    return prepare(api, config, root)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (PreparationError, urllib.error.URLError, OSError, ValueError, KeyError) as exc:
        print(str(exc) if isinstance(exc, PreparationError) else
              "Could not prepare materials. Check credentials, connection and workspace permissions.")
        raise SystemExit(1)
