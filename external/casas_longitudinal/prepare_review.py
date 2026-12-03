"""Generate review-only packets from aggregate label spellings and counts. Never read events."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "inventory/review_input.csv"
BASE = {
    "SLEEP": "Sleep Sleeping", "BED_TO_TOILET": "Bed_Toilet_Transition Bed_to_Toilet",
    "TOILET": "Toilet", "PERSONAL_HYGIENE": "Personal_Hygiene Groom", "BATHE": "Bathe Shower",
    "DRESS": "Dress", "COOK": "Cook Cook_Breakfast Cook_Lunch Cook_Dinner Meal_Preparation",
    "EAT": "Eat Eat_Breakfast Eat_Lunch Eat_Dinner Eating Dine",
    "WASH_DISHES": "Wash_Dishes Wash_Breakfast_Dishes Wash_Lunch_Dishes Wash_Dinner_Dishes",
    "TAKE_MEDICINE": "Take_Medicine Morning_Meds Evening_Meds", "RELAX": "Relax Watch_TV Read",
    "WORK": "Work Work_At_Table Work_At_Desk",
}
DRAFT_EXTRA = {
    "Nap": ("SLEEP", "Names a sleep episode; SLEEP is not restricted to nighttime."),
    "Sleep_Out_Of_Bed": ("SLEEP", "Explicit sleep episode; location qualifier only."),
    "Work_On_Computer": ("WORK", "Explicit work episode; device qualifier only."),
    "Go_To_Sleep": ("EXCLUDE", "Transition into sleep, not the sleep episode."),
    "Wake_Up": ("EXCLUDE", "Transition out of sleep, not the sleep episode."),
    "Drink": ("EXCLUDE", "Not explicitly an eating episode."),
    "Respirate": ("EXCLUDE", "Does not explicitly identify any target class or medication use."),
    **{k:("EXCLUDE", "Outside the twelve target classes.") for k in ("Exercise","Housekeeping","Laundry","Phone")},
}
EXCLUDED = {"Leave_Home","Enter_Home","Step_Out","Other_Activity","Entertain_Guests",""}


def main():
    labels = {s:(target,"Exact protocol example.") for target,ss in BASE.items() for s in ss.split()}
    labels.update(DRAFT_EXTRA)
    labels.update({s:("EXCLUDE","Mandatory protocol exclusion.") for s in EXCLUDED})
    with SOURCE.open(newline="") as f:
        rows = list(csv.DictReader(f))
    if {r["raw_label"] for r in rows} - labels.keys():
        raise SystemExit("STOP: new raw label needs a names-only disposition")
    with (ROOT/"mapping.proposed.csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["raw_label","canonical_or_EXCLUDE","basis_not_reviewed"])
        w.writerows((r["raw_label"],*labels[r["raw_label"]]) for r in rows)
    instruction = (
        "# Independent label review: ChatGPT / Claude\n\n"
        "Review independently in separate sessions. Read only this packet. Do not request events, home IDs, dates, "
        "durations, interval scores, model rankings or the other reviewer's decision. These are event-label counts, "
        "not counts of completed activities. No API purchase is authorized.\n\n"
        "For EVERY observed exact spelling return raw_label, one of the 12 canonical classes or EXCLUDE, "
        "and a short rationale. Blank is an actual empty label. Do not add classes. "
        "Always exclude entry/exit, Step_Out, Other_Activity, blank and guest/visitor-related labels. "
        "Merge meals within COOK, EAT and WASH_DISHES. Distinguish activities from transitions. "
        "For labels not explicitly listed, decide from spelling and counts only; flag uncertainty. "
        "Identify your model and review date. Do not declare the mapping frozen.\n\n"
        "Protocol examples (not all need to occur):\n\n"
        + "\n".join(f"- {k}: {v.replace(' ', ', ')}" for k,v in BASE.items())
        + "\n\nObserved counts after exact event de-duplication:\n\n```csv\n"
        + SOURCE.read_text() + "```\n")
    (ROOT/"LABEL_REVIEW.md").write_text(instruction)
    receipt=dict(review_input_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                 review_packet_sha256=hashlib.sha256(instruction.encode()).hexdigest(),
                 observed_nonempty_labels=sum(bool(r["raw_label"]) for r in rows),
                 proposed_dispositions=len(rows),chatgpt="not_received",claude="not_received",
                 frozen=False)
    (ROOT/"inventory/review_packet.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__ == "__main__":
    main()
