import argparse

from src.bootstrap import bootstrap
from src.core.config_loader import load_config
from src.core.pipeline import run_pipeline


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True, choices=["am", "pm"])
    return parser.parse_args()


def main():
    args = parse_args()
    config = load_config()
    deps = bootstrap(config)
    logger = deps["logger"]
    logger.info("Config loaded")
    run_pipeline(config, args.mode, logger, deps)


if __name__ == "__main__":
    main()
