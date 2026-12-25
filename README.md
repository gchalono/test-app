# csvstats

Usage:

```bash
python3 -m csvstats path/to/file.csv
python3 -m csvstats --columns a,b path/to/file.csv
python3 -m csvstats --json path/to/file.csv
```

The first row is treated as the header. Missing cells are empty or whitespace-only. Quoted CSV fields with commas and newlines are supported.
