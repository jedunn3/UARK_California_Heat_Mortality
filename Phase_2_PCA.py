# PCA approach
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.metrics import root_mean_squared_error
from sklearn.linear_model import LinearRegression


import pandas as pd
import numpy as np


outpath_name = 'By_Classes'

df = pd.read_csv('phase2data_UPDATED.csv')

results = []
prediction = []
all_loadings = []

data_X = df[[#"ZIP_CODE", "year",
           #"Total65_74percent", "Total75pluspercent", "class6", 
           "Total65_74percent", "Total75pluspercent", 
           "zip_male", "zip_black",
           "NDVI.mean", "PM25", 
           "zip_one_person", "zip_renter",        
           "zip_low_ed"]]
data_Y = df[['Mortality_Deviation']]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(data_X)
X_scaled = pd.DataFrame(X_scaled, columns=data_X.columns, index=data_X.index)


#pca = PCA()
#X_pca = pca.fit_transform(X_scaled)

#print("Explained variance:", pca.explained_variance_ratio_)
#print("Cumulative:", np.cumsum(pca.explained_variance_ratio_))


#Train a model to assess learning
for seed in range(10):
    
    for class_num in range (2,5):
    
        print(f"Get a load of this guy working on seed {seed} and class {class_num}")

        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, data_Y, test_size=0.3, random_state=seed
        )

        # Keep the original indices
        test_indices = X_test.index
        
        # FIT PCA ON TRAINING DATA ONLY
        pca = PCA(n_components=4)
        X_train_pca = pca.fit_transform(X_train)
        X_test_pca = pca.transform(X_test)  # Transform test with fitted PCA
        
        loadings_df = pd.DataFrame(
            pca.components_,
            columns=data_X.columns
        )
        loadings_df['Seed'] = seed
        loadings_df['Class'] = class_num
        loadings_df['PC'] = [f'PC{i+1}' for i in range(4)]

        # Reorder columns
        loadings_df = loadings_df[['Seed', 'Class', 'PC'] + list(data_X.columns)]
        all_loadings.append(loadings_df)


        # Linear regression on PCs
        lr = LinearRegression()
        lr.fit(X_train_pca, y_train)
        
        r2_pca = lr.score(X_test_pca, y_test)
        y_pred = lr.predict(X_test_pca)
        rmse_pca = root_mean_squared_error(y_test, y_pred)
        
        # Save loadings as separate columns
        loadings = pca.components_  # Shape: (4, 9)

        results_row = pd.DataFrame({
            'Seed': [seed],
            'Class': [class_num],
            'RMSE': [rmse_pca],
            'R2': [r2_pca],
            'Explained_Var': [np.sum(pca.explained_variance_ratio_)]
        })
        results.append(results_row)

        prediction_row = pd.DataFrame({
                'Seed': seed,
                'Class': class_num,
                'zip_code': df.loc[test_indices, 'ZIP_CODE'].values,  # or whatever column has zip
                'year': df.loc[test_indices, 'year'].values,  # if you have year too
                'y_actual': y_test.values.squeeze(),
                'y_pred': y_pred.squeeze(),
                'residual': (y_test.values - y_pred).squeeze()
        })

        prediction.append(prediction_row)

# Then at the end:
all_results_df = pd.concat(prediction, ignore_index=True)
all_results_df.to_csv(f'PCA_Phase_2_Zip_Predictions_{outpath_name}.csv', index=False)
print("\n")

all_loadings_df = pd.concat(all_loadings, ignore_index=True)
all_loadings_df.to_csv(f'PCA_Phase_2_Zip_Loadings_{outpath_name}.csv', index=False)
print("\n")

results_df = pd.concat(results, ignore_index=True)
results_df.to_csv(f'PCA_Phase_2_Zip_Results_{outpath_name}.csv', index = False)
