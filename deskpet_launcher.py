# -*- coding: utf-8 -*-
"""打包入口：默认打开总控；带 --pet 时运行桌宠独立进程。"""
import sys


def run():
    args = sys.argv[1:]
    if "--pet" in args:
        sys.argv = [sys.argv[0]] + [a for a in args if a != "--pet"]
        import pet_app
        pet_app.main()
    else:
        import main
        main.main()


if __name__ == "__main__":
    run()
