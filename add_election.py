#!/usr/bin/env python
"""
Add one election to theOneRing.csv and totalsByYear.csv, deriving Voter Weight and Swing Weight from raw results.

usage: ./add_election.py YEAR TOTAL_POPULATION
Reads data/results/YEAR.csv. Afterwards set YEAR_N in metadata.py and rerun multi_ring_filebuilder.py.
"""
import argparse
import csv

from metadata import DataFiles


# these states can split their electors, so their Swing Weight is left blank
SPLIT_ELECTOR_STATES = {'ME', 'NE'}
PARTIES = ['Democrat', 'Republican']


def read_rows(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f))


def derive_columns(results):
    """
    map each state abbreviation, plus 'US', to its list of theOneRing.csv values for this election
    """
    total_ec = sum(r['ec'] for r in results.values())
    total_votes = sum(r['votes'] for r in results.values())
    winner = max(PARTIES, key=lambda party: sum(r['ec_by_party'][party] for r in results.values()))
    loser = next(party for party in PARTIES if party != winner)
    votes_per_elector = total_votes / total_ec

    derived = {}
    for abbrev, r in results.items():
        voter_weight = votes_per_elector / (r['votes'] / r['ec'])
        # the margin is negative where the state backed the candidate who lost the presidency
        margin = r['votes_by_party'][winner] - r['votes_by_party'][loser]
        swing_weight = '' if abbrev in SPLIT_ELECTOR_STATES else f"{r['votes'] / margin * voter_weight:.2f}"
        derived[abbrev] = [r['ec'], r['votes'], f'{voter_weight:.2f}', margin, swing_weight, winner if margin > 0 else loser]

    us_margin = sum(r['votes_by_party'][winner] - r['votes_by_party'][loser] for r in results.values())
    derived['US'] = [total_ec, total_votes, f'{votes_per_elector:.2f}', us_margin, f'{total_votes / us_margin:.2f}', winner]
    return derived


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('year', type=int)
    parser.add_argument('population', type=int, help='total US population in that year')
    args = parser.parse_args()
    dfiles = DataFiles()

    results = {}
    with open(f'data/results/{args.year}.csv', encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            results[row['Abbrev']] = {
                'ec': sum(int(row[f'{party} EC votes']) for party in PARTIES),
                'votes': int(row['Votes counted']),
                'ec_by_party': {party: int(row[f'{party} EC votes']) for party in PARTIES},
                'votes_by_party': {party: int(row[f'{party} votes']) for party in PARTIES},
            }

    ring = read_rows(dfiles.THE_ONE_RING)
    totals = read_rows(dfiles.TOTALS_BY_YEAR)
    if f'{args.year} EC votes' in ring[0] or any(row[0] == str(args.year) for row in totals):
        parser.error(f'{args.year} has already been added')
    missing = {row[0] for row in ring[1:]} ^ (set(results) | {'US'})
    if missing:
        parser.error(f'states do not match {dfiles.THE_ONE_RING}: {sorted(missing)}')

    derived = derive_columns(results)
    ring[0] += [f'{args.year} {name}' for name in
                ['EC votes', 'Votes counted', 'Vote weight', 'Vote margin', 'Swing weight', 'Party']]
    for row in ring[1:]:
        row += derived[row[0]]

    total_ec, total_votes = derived['US'][:2]
    state_count = len(results)
    totals.append([
        args.year, total_ec, total_ec, total_votes, round(total_votes / total_ec), max(r['ec'] for r in results.values()),
        args.population, f'{100 * total_votes / args.population:.2f}', state_count, state_count])

    for path, rows in [(dfiles.THE_ONE_RING, ring), (dfiles.TOTALS_BY_YEAR, totals)]:
        with open(path, 'w', encoding='utf-8', newline='') as f:
            csv.writer(f, lineterminator='\r\n').writerows(rows)
    print(f"added {args.year}: {state_count} states, {total_ec} electors, {total_votes} votes")


if __name__ == '__main__':
    main()
