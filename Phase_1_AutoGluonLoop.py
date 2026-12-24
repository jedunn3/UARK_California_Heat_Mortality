import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
import shap

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder
from autogluon.tabular import TabularDataset, TabularPredictor


results = []
all_importance = []
all_lb = []

output = 'Debugged_Check'

#let's read in that data
df = pd.read_csv("full_climate_complete_UPDATED_2_0.csv")

data = df[['Month',
           "tmax_anomaly", "tmin_anomaly", "tave_anomaly", 
           "hot_days", "warm_nights", 
           'Monthly_CDD','Monthly_Tropical_Nights','max_3day_tmax', 'max_3day_tmin',
           'monthly_range', 'monthly_var',
           'over_65_percent','poverty_status','class6','mortality_rate']]
label = 'mortality_rate'
data = data[(data['Month'] > 4) & (data['Month'] < 10)]

for seed in range(10):

    for class_num in range(1, 7):

        data_loop = data[data['class6'] == class_num]
        data_prep = data_loop[['Month',
           "tmax_anomaly", "tmin_anomaly", "tave_anomaly", 
           "hot_days", "warm_nights", 
           'Monthly_CDD','Monthly_Tropical_Nights','max_3day_tmax', 'max_3day_tmin',
           'monthly_range', 'monthly_var',
           'over_65_percent','poverty_status','mortality_rate']]

        #Split the test and training data
        train_data, test_data = train_test_split(
            data_prep,
            test_size=0.3, #Split 80/20 for testing and training
            random_state=seed #Setting the seed
        )


        predictor = TabularPredictor(
            label=label, 
            verbosity = 2).fit(
            train_data, 
            presets='medium_quality_faster_train',  # keeps things manageable
            time_limit=60  # optional: prevents runaway training
        )
        y_pred = predictor.predict(test_data.drop(columns=[label]))

        print(f"Seed {seed} Class {class_num}")

        perf = predictor.evaluate(test_data)

        rmse = np.sqrt(((test_data[label] - y_pred) ** 2).mean())
        r2 = perf['r2']

        results.append({
            'Seed': seed,
            'Class': class_num,
            'RMSE': rmse,
            'R2': r2,
            'Prediction_Mean': np.mean(y_pred),
            'Prediction_SD': np.std(y_pred)
        })

        # Feature importance (AutoGluon version of SHAP-lite)
        importance = predictor.feature_importance(test_data)

        importance['Seed'] = seed
        importance['Class'] = class_num
        importance['Feature'] = importance.index

        all_importance.append(importance.reset_index(drop=True))

        lb = predictor.leaderboard(test_data)
        lb['Seed'] = seed
        lb['Class'] = class_num
        if 'model' in lb.columns:
            lb['Model_Name'] = lb['model']
        else:
            lb['Model_Name'] = lb.index

        all_lb.append(lb.reset_index(drop = True))

        print(f"Seed {seed} Class {class_num}")
        print(perf)
        print("\n")

        #print(predictor.evaluate(test_data))
        #print(predictor.leaderboard(test_data))

# Save results
results_df = pd.DataFrame(results)
results_df.to_csv(
    f'/data/Phase_1_Results/Autogluon_Results_{output}.csv', 
    index=False)

importance_df = pd.concat(all_importance, ignore_index=True)
importance_df.to_csv(
    f'/data/Phase_1_Results/AutoGluon_feature_importance_{output}.csv', 
    index=False)

lb_df = pd.concat(all_lb, ignore_index=True)
lb_df.to_csv(
    f'/data/Phase_1_Results/AutoGluon_leaderboard_{output}.csv', 
    index=False
)