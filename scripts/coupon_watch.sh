#!/usr/bin/env bash
# 华为云代金券/积分监控（只读）：stdout 为空则不投递。
# 必须用系统 python3.12 跑，SDK(huaweicloudsdkbss) 装在系统解释器里。
exec /usr/bin/python3.12 /root/.hermes/scripts/coupon_watch.py
