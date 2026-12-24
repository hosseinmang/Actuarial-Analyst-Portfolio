"""Expanding-window challenger for the annual change in the national NPL share."""
import statistics as st
from run import OUT, read, save


def predict(rows):
    for i in range(6,len(rows)):
        hist = rows[:i]
        x = [float(r["prior_lending_pct"]) for r in hist]
        y = [float(r["change_pp"]) for r in hist]
        slope = st.covariance(x,y)/st.variance(x)
        pred = st.mean(y)+slope*(float(rows[i]["prior_lending_pct"])-st.mean(x))
        actual = float(rows[i]["change_pp"])
        yield dict(year=rows[i]["year"],train_end=hist[-1]["year"],slope=slope,
                   forecast_pp=pred,actual_pp=actual,error_flat=abs(actual),error_model=abs(actual-pred))


if __name__=="__main__":
    scores = list(predict(read(OUT/"bank.csv")))
    save("credit",scores)
    print("NPL MAE (flat, model)",*[st.mean(r[k] for r in scores) for k in ("error_flat","error_model")])
