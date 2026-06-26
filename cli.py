"""CLI entrypoint for Civic Foresight."""

from engine.pipeline import analyze_districts, get_district_memo


def main() -> None:
    ranked = analyze_districts()
    print("\n=== Civic Foresight — Top Districts at Risk ===\n")
    for row in ranked[:5]:
        print(
            f"[{row['risk_score']:>5.1f}] {row['district']:<22} "
            f"gap={row['dominant_gap']:<12} demand={row['service_demand_index']:.0f} "
            f"inflow={row['inflow_pressure']:.0f}"
        )

    top = ranked[0]["district"]
    memo = get_district_memo(top)
    if memo:
        print(f"\n--- Sample memo: {top} ---\n")
        print(memo["memo"])


if __name__ == "__main__":
    main()
