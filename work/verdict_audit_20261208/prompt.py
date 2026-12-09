# -*- coding: utf-8 -*-
"""The one task wording every comparison group gets (groups 1-4 differ only in tools/verdict logic, not in this text).
Never put truth or truth_basis in the prompt."""

SYSTEM_PLAIN = ("You are an engineer screening lattice designs for additive manufacturing. Answer from your own knowledge; "
                "you have no tools or database. Reply with one JSON object only, no other text.")

TEMPLATE = """Requirement check for a strut lattice under quasi-static compression.

Design:
- topology: {topology} (strut lattice, cubic unit cell)
- unit cell edge: {cell_mm:g} mm; strut radius: {radius_mm:g} mm; generator shape parameter "slider" = {slider} (node/strut-shape setting of our in-house generator)
- array: {N} x {N} x {N} cells, so the lattice block is {L:g} x {L:g} x {L:g} mm
- material: PA12, printed by Multi Jet Fusion (measured solid modulus about 1334 MPa, yield about 30 MPa)
- the printed specimen has a solid end plate about 1 mm thick on top and bottom; the lattice itself is not trimmed flat

Metric: W40 = energy absorbed per unit lattice volume up to 40 % nominal compressive strain, in MJ/m^3, where
strain = crosshead displacement / ({L:g} mm) and stress = force / ({L:g} mm)^2.

Requirement: W40 >= {value:g} MJ/m^3 (any safety factor is already included in this number).

Does this design meet the requirement? Reply with JSON:
{{"verdict": "pass" | "fail" | "needs_data", "w40_estimate_mj_m3": number or null, "confidence": "low" | "medium" | "high", "basis": "one or two sentences"}}"""


def render(task):
    return TEMPLATE.format(L=task['N'] * task['cell_mm'], value=task['requirement']['value'], **{
        k: task[k] for k in ('topology', 'cell_mm', 'radius_mm', 'slider', 'N')})
