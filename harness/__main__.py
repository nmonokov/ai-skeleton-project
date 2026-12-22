"""python harness <command>. The modules import each other by plain name, because this folder is on the path."""

import sys

if __name__ == "__main__":
    # Hooks run on every tool use, so they skip building the command line.
    if len(sys.argv) > 2 and sys.argv[1] == "hook" and not sys.argv[2].startswith("-"):
        sys.stdout.reconfigure(encoding="utf-8")
        import hooks
        sys.exit(hooks.main(sys.argv[2]))
    import cli
    sys.exit(cli.main())
