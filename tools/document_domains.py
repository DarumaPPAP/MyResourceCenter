"""Validation for optional canonical document domains on presentations."""
from __future__ import annotations


def validate_document_domains(rows, domain_registry, *, all_approved=False):
    """Return errors for malformed or noncanonical approved presentations.

    Empty arrays are valid and mean unclassified. The domain registry accepts
    only its canonical value keys; aliases and inferred values are outside this
    contract.
    """
    if not isinstance(rows, list):
        return ["document-presentation must be an array"]
    if isinstance(domain_registry, dict):
        canonical = set(domain_registry)
    else:
        try:
            canonical = set(domain_registry or ())
        except TypeError:
            canonical = set()

    errors = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"document-presentation[{index}] must be an object")
            continue
        if not all_approved and row.get("publicationState") != "public-metadata-approved":
            continue

        label = row.get("documentId") or row.get("resourceId") or f"document-presentation[{index}]"
        domains = row.get("domains")
        if not isinstance(domains, list):
            errors.append(f"{label}: domains must be an array")
            continue
        seen = set()
        for domain in domains:
            if not isinstance(domain, str) or not domain.strip():
                errors.append(f"{label}: invalid domain value: {domain!r}")
                continue
            if domain in seen:
                errors.append(f"{label}: duplicate domain in domains: {domain}")
                continue
            seen.add(domain)
            if domain not in canonical:
                errors.append(f"{label}: unknown canonical domain in domains: {domain}")
    return errors
