"""plan.md's two rules, applied to the measures."""


def outcome(m, bars):
    """"found", "partly" or "not found". ``m``: the six measures, or None when the search left no readout."""
    if m is None:
        return "not found"
    # A share of no windows is None and meets no bar.
    real = m["kills_sooner"] >= bars.kills_sooner and m["falls_without_shots"] is not None and m["falls_without_shots"] <= bars.falls_without_shots
    if not real:
        return "not found"
    whole = m["falls_with_shots"] >= bars.falls_with_shots and m["wins_emptied"] >= bars.wins_emptied and m["losses_not_emptied"] >= bars.losses_not_emptied and m["leaving_counted"] <= bars.leaving_counted
    return "found" if whole else "partly"


def usable(m, bars):
    """Whether the picture's signal meets its three bars."""
    return m["pixel_rate_without_shots"] is not None and m["pixel_rate_without_shots"] <= bars.pixel_rate_without_shots and m["pixel_losses_below"] >= bars.pixel_losses_below and m["pixel_longest_flat_s"] <= bars.pixel_longest_flat_s
