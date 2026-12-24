"""Stylised European floor on a static asset pool, amounts in Rm."""
import math
from run import DATA, read, save


def put(spot, strike, rate, vol, n):
    up = math.exp(vol/math.sqrt(n))
    down = 1/up
    cash = (1+rate)**(1/n)
    if not down < cash < up:
        raise ValueError("Invalid replication assumptions")
    q = (cash-down)/(up-down)
    values = [max(0,strike-spot*up**(2*j-n)) for j in range(n+1)]
    for i in range(n,0,-1):
        if i==1:
            delta = (values[1]-values[0])/(spot*(up-down))
        values = [((1-q)*values[j]+q*values[j+1])/cash for j in range(i)]
    return values[0],delta


def hedge():
    p = read(DATA/"pensions.csv")[-1]
    asset = int(p["assets"])
    strike = int(p["accrued"])
    for vol in (.10,.20,.30):
        for steps in (50,100,200,400):
            premium,delta = put(asset,strike,.05,vol,steps)
            yield dict(volatility=vol,steps=steps,premium=premium,delta=delta,
                       cost_pct_assets=100*premium/asset)


if __name__=="__main__":
    save("hedge",hedge())
