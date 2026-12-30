"""Text and HTML bodies for the emails Mathlytic sends."""
from html import escape

BLUE, INK, MUTED, LINE, PAPER = "#2441C4", "#15203B", "#4A5570", "#D9E0E9", "#F2F6F3"
OUTCOME = {
    "correct": ("Correct", "&#10003;", "#1E7B45"),
    "incorrect": ("Incorrect", "&#10007;", "#B4232A"),
    "incomplete": ("Incomplete", "&hellip;", "#8A5A00"),
    "uncertain": ("Uncertain – needs clarification", "?", MUTED),
}
ROLE_NOTE = {
    "first_error": "first mistake",
    "propagated_error": "repeats an earlier mistake",
    "independent_error": "new mistake",
    "follow_on_error": "may follow from an earlier mistake",
}


def _page(title: str, inner: str) -> str:
    return f"""<!doctype html>
<html><body style="margin:0;padding:0;background:{PAPER};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{PAPER};padding:24px 12px;">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border:1px solid {LINE};border-radius:10px;font-family:Arial,Helvetica,sans-serif;color:{INK};">
<tr><td style="padding:20px 28px;border-bottom:3px solid {BLUE};">
<span style="font-family:Georgia,'Times New Roman',serif;font-size:24px;font-weight:bold;color:{BLUE};">Mathlytic</span>
</td></tr>
<tr><td style="padding:24px 28px 8px;">
<h1 style="margin:0 0 12px;font-family:Georgia,'Times New Roman',serif;font-size:22px;font-weight:normal;color:{INK};">{title}</h1>
{inner}
</td></tr>
<tr><td style="padding:16px 28px 24px;font-size:12px;color:{MUTED};border-top:1px solid {LINE};">
Sent by Mathlytic, a step-by-step differentiation practice platform.
</td></tr>
</table>
</td></tr></table>
</body></html>"""


def reset_email(name: str, link: str, minutes: int) -> tuple[str, str]:
    text = (f"Hi {name},\n\nWe received a request to reset your Mathlytic password.\n"
            f"Open this link within {minutes} minutes to choose a new password:\n\n{link}\n\n"
            "If you did not ask for this, you can ignore this email. Your password stays the same.")
    inner = f"""
<p style="margin:0 0 16px;font-size:15px;line-height:1.5;">Hi {escape(name)}, we received a request to reset your password.
The link works once and expires in {minutes} minutes.</p>
<p style="margin:0 0 20px;"><a href="{escape(link)}" style="display:inline-block;padding:12px 22px;background:{BLUE};color:#ffffff;
text-decoration:none;font-weight:bold;border-radius:8px;font-size:15px;">Choose a new password</a></p>
<p style="margin:0 0 16px;font-size:13px;color:{MUTED};line-height:1.5;">If you did not ask for this, ignore this email.
Your password stays the same.</p>"""
    return text, _page("Reset your password", inner)


def share_email(student_name: str, note: str | None, topic: str, expression: str, status: str,
                active_seconds: int, steps: list[dict], has_graph: bool) -> tuple[str, str]:
    """Steps: dicts with label, input_text, outcome, mistake (or None) and role."""
    result = {"solved": "Solved", "not_solved": "Gave up"}.get(status, "In progress")
    time_text = f"{active_seconds // 60} min {active_seconds % 60} s"

    lines = [f"{student_name} shared a Mathlytic differentiation attempt with you.", ""]
    if note:
        lines += [f"Message from the student: {note}", ""]
    lines += [f"Topic: {topic}", f"Question: find dy/dx for y = {expression}", f"Result: {result}",
              f"Active time: {time_text}", "", "Steps and automatic feedback:"]
    for s in steps:
        word = OUTCOME.get(s["outcome"], OUTCOME["uncertain"])[0]
        line = f"  {s['label']}: {s['input_text']}  ->  {word}"
        if s["mistake"]:
            line += f" (likely mistake: {s['mistake']})"
        if s["role"] in ROLE_NOTE:
            line += f"  [{ROLE_NOTE[s['role']]}]"
        lines.append(line)
    if not steps:
        lines.append("  (no steps were recorded)")
    if has_graph:
        lines += ["", "The graph of the function and its derivative is attached."]
    lines += ["", "Reply to this email to reach the student."]

    rows = []
    for s in steps:
        word, mark, colour = OUTCOME.get(s["outcome"], OUTCOME["uncertain"])
        detail = []
        if s["mistake"]:
            detail.append(f"Likely mistake: {escape(s['mistake'])}")
        if s["role"] in ROLE_NOTE:
            detail.append(ROLE_NOTE[s["role"]].capitalize())
        detail_html = f'<div style="font-family:Arial,Helvetica,sans-serif;font-size:12px;color:{MUTED};margin-top:4px;">{". ".join(detail)}</div>' if detail else ""
        rows.append(f"""<tr>
<td style="padding:10px 8px;border-top:1px solid {LINE};font-size:13px;color:{MUTED};white-space:nowrap;vertical-align:top;">{escape(s['label'])}</td>
<td style="padding:10px 8px;border-top:1px solid {LINE};font-family:'Courier New',monospace;font-size:14px;vertical-align:top;">{escape(s['input_text'])}{detail_html}</td>
<td style="padding:10px 8px;border-top:1px solid {LINE};font-size:13px;font-weight:bold;color:{colour};white-space:nowrap;vertical-align:top;">{mark} {word}</td>
</tr>""")
    if not rows:
        rows.append(f'<tr><td colspan="3" style="padding:10px 8px;color:{MUTED};">No steps were recorded.</td></tr>')

    note_html = (f'<p style="margin:0 0 16px;padding:12px 14px;background:{PAPER};border-left:3px solid {BLUE};'
                 f'font-size:14px;line-height:1.5;">{escape(note)}</p>') if note else ""
    graph_html = (f'<p style="margin:20px 0 4px;font-size:14px;font-weight:bold;">Function and derivative</p>'
                  f'<img src="cid:graph" width="544" alt="Graph of the function and its derivative" '
                  f'style="display:block;width:100%;max-width:544px;height:auto;border:1px solid {LINE};border-radius:6px;">') if has_graph else ""
    result_colour = "#1E7B45" if status == "solved" else INK
    inner = f"""
<p style="margin:0 0 16px;font-size:15px;line-height:1.5;">{escape(student_name)} shared an attempt with you.</p>
{note_html}
<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 20px;font-size:14px;">
<tr><td style="padding:3px 16px 3px 0;color:{MUTED};">Question</td><td style="padding:3px 0;">Find dy/dx for y = <b>{escape(expression)}</b></td></tr>
<tr><td style="padding:3px 16px 3px 0;color:{MUTED};">Topic</td><td style="padding:3px 0;">{escape(topic)}</td></tr>
<tr><td style="padding:3px 16px 3px 0;color:{MUTED};">Result</td><td style="padding:3px 0;font-weight:bold;color:{result_colour};">{result}</td></tr>
<tr><td style="padding:3px 16px 3px 0;color:{MUTED};">Active time</td><td style="padding:3px 0;">{time_text}</td></tr>
</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border-bottom:1px solid {LINE};">
{''.join(rows)}
</table>
{graph_html}
<p style="margin:20px 0 16px;font-size:13px;color:{MUTED};line-height:1.5;">The feedback was produced automatically by Mathlytic.
Reply to this email to reach {escape(student_name)}.</p>"""
    return "\n".join(lines), _page("A differentiation attempt was shared with you", inner)


def test_email() -> tuple[str, str]:
    text = "This is a test email from Mathlytic. If you can read it, Gmail sending works."
    inner = """
<p style="margin:0 0 16px;font-size:15px;line-height:1.5;">If you can read this, Mathlytic can send email through Gmail.
Password reset links and shared attempts will now arrive in real inboxes.</p>"""
    return text, _page("Gmail sending works", inner)
