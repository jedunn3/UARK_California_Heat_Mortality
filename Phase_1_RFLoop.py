import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
import shap

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder

outpath_name = 'ENTIRE_CLIMATE_HEATWAVE_UPDATED_2_0'

results = []
all_shap = []

#let's read in that data
#df = pd.read_csv("/Users/eston/Documents/Research/Thesis/Climate Vulnerability/data/heat_wave_death_data_min_max.csv")
df = pd.read_csv("data/full_climate_complete_UPDATED_2_0.csv")
#data = df[['Month','Monthly_CDD','Monthly_Tropical_Nights', 
#           'max_3day_tmax', 'max_3day_tmin',
#           'over_65_percent','poverty_status','class6','mortality_rate']]
data = df[['Month',
           "tmax_anomaly", "tmin_anomaly", "tave_anomaly", 
           "hot_days", "warm_nights", 
           'Monthly_CDD','Monthly_Tropical_Nights','max_3day_tmax', 'max_3day_tmin',
           'monthly_range', 'monthly_var',
           'over_65_percent','poverty_status','class6','mortality_rate']]

data = data[(data['Month'] > 4) & (data['Month'] < 10)]


for seed in range(10):

    for class_num in range(1, 7):
            
        data_loop = data[data['class6'] == class_num]
        data_X = data_loop[['Month', 
                            "tmax_anomaly", "tmin_anomaly", "tave_anomaly",
                            "hot_days", "warm_nights",
                            'Monthly_CDD','Monthly_Tropical_Nights','max_3day_tmax', 'max_3day_tmin',
                            'monthly_range', 'monthly_var',
                            'over_65_percent','poverty_status']]
        data_Y = data_loop['mortality_rate']


        #Split the test and training data
        X_train, X_test, y_train, y_test = train_test_split(
            data_X, data_Y,
            test_size=0.3, #Split 70/30 for testing and training
            random_state=seed #Setting the seed
        )


        regressor = RandomForestRegressor(
            n_estimators=100, #100 trees
            random_state=seed, #Setting the seed
            oob_score=True
        )

        #Model outputs
        print(f"Seed {seed} Class {class_num} Results")
        regressor.fit(X_train, y_train)

        # SHAP
        explainer = shap.TreeExplainer(regressor)  # TreeExplainer is faster and more accurate for Random Forests
        shap_values = explainer(X_test)  # compute once and reuse

        shap_df = pd.DataFrame(shap_values.values, columns=X_test.columns)
        shap_df['Seed'] = seed
        shap_df['Class'] = class_num

        all_shap.append(shap_df)

        # Results
        print("Out-of-Bag Score:", regressor.oob_score_)
        y_pred = regressor.predict(X_test)

        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        print("Root Mean Squared Error:", rmse)

        r2 = r2_score(y_test, y_pred)
        print("R-squared:", r2)

        pred_mean = np.average(y_pred)
        pred_sd = np.std(y_pred)
        print(f'Aggregate average mortality: {pred_mean}')
        print(f'Aggregate std of mortality: {pred_sd}')  

        results_row = pd.DataFrame({
        'Seed': [seed],
        'Class': [class_num],
        'RMSE': [rmse],
        'R2': [r2],
        'Prediction_Mean': [pred_mean],
        'Prediction_SD': [pred_sd]
            })
    
        results.append(results_row) 
        print("\n")
results_df = pd.concat(results, ignore_index=True)
results_df.to_csv(f'/data/Phase_1_Results/RF_Phase_1_Zip_{outpath_name}.csv')

final_shap = pd.concat(all_shap, ignore_index=True)
final_shap.to_csv(f'/data/Phase_1_Results/RF_SHAP_All_Zip_{outpath_name}.csv', index=False)
#final_shap.to_csv('/data/Phase_1_Results/RF_SHAP_Tmax_Zip.csv', index=False)
