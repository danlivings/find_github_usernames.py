# find_github_usernames.py

This is a utility script to find short usernames that are still available on
GitHub.

## Why?
I was curious to see whether there were any three-character GitHub usernames
still up for grabs. Unfortunately, GitHub's API kinda sucks for this use case,
and I didn't fancy indexing all ~150 million GitHub users to do an exhaustive
search.

So instead, I built this, which tries to randomly sample the GitHub username
space. Theoretically, by randomly generating usernames, it should be possible to
get a representative sample and estimate how many usernames are still available.

As it turns out, three-character usernames are probably almost entirely gone. I
didn't find a single one that was available. However, it seems that there's
probably around 15-20% of four-character usernames available, even when
restricting the search to only the alphabet (no numbers or `-`).

## How?
This script gathers candidate usernames through one of two strategies, depending
on how the script is run:
- Concatenating characters chosen at random from the given pool until the
  username is the desired length, and then inserting the username into a set to
  prevent duplicates, and repeating until the desired number of username
  candidates has been created
- Generating all possible usernames using the pool of characters of the desired
  length, and then randomly knocking out candidates until the remaining list has
  the desired number of candidates

(There's probably some analysis that can be done to determine when the best time
to swap strategies is, but I've arbitrarily set it so that the first strategy is
used until the desired number of candidates is half the total search space.)

Once all the candidates have been gathered, it requests each in turn from an
undocumented endpoint that I found from seeing what the GitHub login form does
when it tells you whether a username is available. For each candidate, the
script records whether it was available, taken, or whether some kind of error
occurred.

Finally, it spits out some statistics, and the list of available usernames. It
also writes that list to the specified file.

## Usage
I wrote this using [Python 3.10](https://www.python.org/downloads/), so although
it should work for any version of Python 3, if you have problems and your
version is older, it might be that.

You can try out the script with some sensible values like this:
```sh
$ python3 -m find_github_usernames 4 100 :a out.txt
```

Help information will be printed when the script is run without arguments:
```sh
$ python3 -m find_github_usernames
usage: find_github_usernames.py [name_length] [tries] [chars] [outfile]
Options:
  [name_length]: How many characters should username candidates be generated
                 with
                 <int>
  [tries]      : How many username candidates should be generated. :all can be
                 used to generate all possible candidates given the criteria
                 <int> | :all
  [chars]      : The character set to use to generate username candidates.
                 Builtin character sets for alphabet characters (:a), numeric
                 characters (:n), alphanumeric characters (:an), and all
                 characters that can be used in a GitHub username (:all) can be
                 used as shorthands
                 <string> | :a | :n | :an | :all
  [outfile]    : The path of the file to save the available usernames to
                 <path>
```
