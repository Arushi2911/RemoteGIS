
import re


KNOWN_ISSUES = [
    {
        "source": "states/Himachal_Pradesh/2015-2016/Degradation/chart.pdf",
        "pattern": r"Total\s+Geographical\s+Area\s*:\s*0\s+Hectares",
        "status": "suspicious",
        "warning": (
            "The source reports a geographical area of 0 hectares "
            "for Himachal Pradesh. This is implausible and may be "
            "a source-data error. Independent verification is needed."
        ),
    },
    {
        "source": "states/Himachal_Pradesh/2005-2006/LULC/stat.pdf",
        "pattern": r"Scrub\s+Land",
        "status": "suspicious",
        "warning": (
            "The Scrub Land statewide total is 3646.94 sq. km, "
            "but the sum of available district values is "
            "2906.50 sq. km. Kangra's cell is blank. "
            "The difference of 740.44 sq. km must not be "
            "presented as a verified Kangra measurement."
        ),
    },
]


def check_passage(text, metadata):
    warnings = []

    source = metadata.get("source_pdf", "")

    for issue in KNOWN_ISSUES:
        if source != issue["source"]:
            continue

        if re.search(
            issue["pattern"],
            text,
            flags=re.IGNORECASE,
        ):
            warnings.append({
                "status": issue["status"],
                "warning": issue["warning"],
                "source": source,
            })

    return warnings


def check_results(results):
    warnings = []
    seen = set()

    for result in results:
        metadata = result.get("metadata", {})
        text = result.get("text", "")

        for warning in check_passage(text, metadata):
            key = (
                warning["source"],
                warning["warning"],
            )

            if key not in seen:
                seen.add(key)
                warnings.append(warning)

    return warnings
