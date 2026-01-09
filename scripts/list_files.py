#!/usr/bin/env python3
"""List all files accessible to the authenticated user on Istari Digital."""

from istari_digital_client import Client, Configuration

PAT = "eID4n0vwjfMiF19zUf89ohfsxUuq0E6_Iu648_AMZca-71M9DmhcbPsFcz0hbmMDRp_txLg"
REGISTRY_URL = "https://registry.stage.istari.app"


def get_client():
    config = Configuration(
        registry_url=REGISTRY_URL,
        registry_auth_token=PAT,
    )
    return Client(config=config)


def list_files():
    client = get_client()
    files_page = client.list_files()

    print(f"Total files: {files_page.total}\n")

    for f in files_page.iter_items():
        if f.revisions:
            rev = f.revisions[0]
            print(f"- {rev.name} (id: {f.id}, size: {rev.size} bytes)")
        else:
            print(f"- (no revision) (id: {f.id})")


if __name__ == "__main__":
    list_files()
