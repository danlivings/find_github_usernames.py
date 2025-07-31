import itertools
import os
import random
import requests
import sys
import time

alpha_chars = 'abcdefghijklmnopqrstuvwxyz'
num_chars = '0123456789'
alphanum_chars = f'{alpha_chars}{num_chars}'
all_chars = f'{alphanum_chars}-'

# Performs the HTTP request to the given URL.
#
# GitHub uses rate limiting (and possibly some more aggressive connection
# cutting) for spammy requests (which this kinda is), so this method is very
# persistent - it will retry up to eight times using exponential backoff.
# If it's unlucky enough to get to attempt eight, it'll have to wait for 256
# seconds, or over four minutes.
def github_request(url):
    max_tries = 8
    
    for i in range(max_tries):
        print('.', end='', flush=True)
        
        failed = False
        try:
            response = requests.get(url)
        except KeyboardInterrupt:
            print('\033[0m', end='')
            raise
        except BaseException:
            print(f'\n\033[93mWarn: {e}\033[90m')
            failed = True
        
        if failed or response.status_code == 429:
            backoff = pow(2, i + 1)

            for _ in range(backoff):
                time.sleep(1)
                print('.', end='', flush=True)
            
            continue
        
        return response
    
    raise(f'Could not do request after {max_tries} attempts.')


# Produces a set containing random strings of length `name_length` using
# characters chosen at random from `chars`.
# The set will contain a total number of strings equal to `tries`.
#
# Example:
# name_length: 4, tries: 100, chars: abcdef
# {
#   dedf,
#   fdba,
#   ccaf,
#   aacb,
#   # 96 more...
# }
def generate_random_candidates(name_length, tries, chars):
    results = set()

    while len(results) < tries:
        results.add(''.join([random.choice(chars) for _ in range(name_length)]))
    
    return results


# Produces a set of strings of length `name_length` by sampling from the
# Cartesian product of `chars` with itself `name_length` times.
# The set will contain a total number of strings equal to `tries`.
#
# Example:
# name_length: 4, tries: 100, chars: abcdef
# {
#   aaaa,
#   aaae,
#   aaba,
#   aabd,
#   # 96 more...
# }
def sample_candidates(name_length, tries, chars):
    results = set([''.join(s) for s in itertools.product(chars, repeat=name_length)])

    while len(results) > tries:
        results.pop(random.randrange(len(results)))

    return results


# Performs the actual search.
#
# The most reliable way to determine if a username is actually available is to
# use the same method that the signup form uses, which is the undocumented
# `GET /signup_check/username?value={username}` endpoint.
#
# However, it returns a variety of weird responses, so the easiest way to parse
# it is to just check for a string like:
# - "{username} is available"
# - "&#39;{username}&#39; is unavailable"
# - "{username} is not available"
# and handle it accordingly.
#
# Between this and the excessive request retrying, it's possible to brute force
# through most of the wackiness that the GitHub server throws up in response to
# these shenanigans.
def search(name_length, tries, chars):
    total_possible = pow(len(chars), name_length)
    
    if tries is None or tries > total_possible:
        tries = total_possible

    search_space_percent = 100.0 * (tries / total_possible)
    
    print(f'Generating {tries} random usernames out of a total of {total_possible} matching criteria ({search_space_percent}%)...')
    if search_space_percent > 50: # TODO: find the optimal percentage to change strategy
        candidate_usernames = sample_candidates(name_length, tries, chars)
    else:
        candidate_usernames = generate_random_candidates(name_length, tries, chars)

    print('Searching for available usernames...\033[90m')
    found = 0
    taken = 0
    error = 0
    found_usernames = set()
    for username in candidate_usernames:
        url = f'https://github.com/signup_check/username?value={username}'
        
        try:
            response = github_request(url)
        except KeyboardInterrupt:
            print('\033[0m', end='')
            raise
        except BaseException as e:
            print(f'\n\033[91mError: {e}\033[90m')
            error += 1
            continue

        if f'{username} is available' in response.text:
            print('\033[92;1mS\033[0m\033[90m', end='', flush=True)
            found += 1
            found_usernames.add(username)
        elif f'{username} is not available' in response.text or f'&#39;{username}&#39; is unavailable' in response.text:
            print('T', end='', flush=True)
            taken += 1
        else:
            print(f'\n\033[91mError: {response.status_code} {response.reason} => {response.text}\033[90m')
            error += 1

    found_percentage = 100.0 * (found / tries)
    taken_percentage = 100.0 * (taken / tries)
    error_percentage = 100.0 * (error / tries)
    print(f'\n\033[0mFound: {found} ({found_percentage}%)')
    print(f'Taken: {taken} ({taken_percentage}%)')
    print(f'Errors: {error} ({error_percentage}%)')
    print()

    found_usernames = sorted(found_usernames)
    
    print('\033[95;1m', end='')
    for username in found_usernames:
        print(username)
    
    print('\033[0m')
    
    return found_usernames


# Prints instructions on usage.
def print_help():
    program_name = os.path.basename(sys.argv[0])
    print(f'usage: {program_name} [name_length] [tries] [chars] [outfile]')
    print('Options:')
    print('  [name_length]: How many characters should username candidates be generated')
    print('                 with')
    print('                 <int>')
    print('  [tries]      : How many username candidates should be generated. :all can be')
    print('                 used to generate all possible candidates given the criteria')
    print('                 <int> | :all')
    print('  [chars]      : The character set to use to generate username candidates.')
    print('                 Builtin character sets for alphabet characters (:a), numeric')
    print('                 characters (:n), alphanumeric characters (:an), and all')
    print('                 characters that can be used in a GitHub username (:all) can be')
    print('                 used as shorthands')
    print('                 <string> | :a | :n | :an | :all')
    print('  [outfile]    : The path of the file to save the available usernames to')
    print('                 <path>')


if __name__ == '__main__':
    args = sys.argv

    if len(args) != 5: # 4 args plus the program name
        print_help()
        sys.exit(1)

    name_length = int(args[1])
    
    match args[2]:
        case ':all':
            tries = None
        case _:
            tries = int(args[2])

    match args[3]:
        case ':a':
            chars = alpha_chars
        case ':n':
            chars = num_chars
        case ':an':
            chars = alphanum_chars
        case ':all':
            chars = all_chars
        case _:
            # dedup the user-provided list of chars
            chars = ''.join(set(args[3]))
    
    filename = args[4]
    
    results = search(name_length, tries, chars)
    
    with open(filename, 'w') as f:
        for username in results:
            print(username, file=f)
