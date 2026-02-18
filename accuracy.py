'''import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split

class LinearRegression:
    def __init__(self, learning_rate=0.01, n_iters=10000):
        self.lr = learning_rate
        self.n_iters = n_iters
        self.weights = None
        self.bias = None

    def fit(self, X, y):
        n_samples, n_features = X.shape
        self.weights = np.zeros(n_features)
        self.bias = 0

        for _ in range(self.n_iters):
            y_pred = np.dot(X, self.weights) + self.bias
            # Gradients
            dw = (1 / n_samples) * np.dot(X.T, (y_pred - y))
            db = (1 / n_samples) * np.sum(y_pred - y)
            
            # Update weights
            self.weights -= self.lr * dw
            self.bias -= self.lr * db

    def predict(self, X):
        return np.dot(X, self.weights) + self.bias

if __name__ == "__main__":
    # 1. Load Dataset
    df = pd.read_csv('studentdata.csv')
    
    # 2. Scale Data: Dividing inputs by 100 for better Gradient Descent convergence
    X = df[["Midterm_Score", "Final_Score", "Projects_Score", "Assignments_Avg"]].values / 100.0
    y = df["percentage"].values

    # 3. Split Data (80% Train, 20% Test)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 4. Train the Model
    regressor = LinearRegression(learning_rate=0.01, n_iters=10000)
    regressor.fit(X_train, y_train)

    
    predictions = regressor.predict(X_test)
    
    
    print(f"Intercept (b): {regressor.bias}")
    print(f"Coefficients (Weights): {regressor.weights}")
    

    # 2. Calculate the Mean of actual y values
    y_mean = np.mean(y_test)

    # 3. Calculate Sum of Squares Residual (Error)
    ss_res = np.sum((y_test - predictions) ** 2)

    # 4. Calculate Total Sum of Squares (Variance)
    ss_tot = np.sum((y_test - y_mean) ** 2)

    # 5. Calculate R-squared Score
    r2_score = 1 - (ss_res / ss_tot)
    
    # 6. Calculate Mean Absolute Error (MAE)
    mae = np.mean(np.abs(y_test - predictions))

    # Print Results
    print("\n" + "="*35)
    print("      MODEL PERFORMANCE REPORT")
    print("="*35)
    print(f"Residual Sum (SS_res): {ss_res:>10.2f}")
    print(f"Total Sum (SS_tot):    {ss_tot:>10.2f}")
    print("-" * 35)
    print(f"Manual R2 Score:       {r2_score:>10.4f}")
    print(f"Mean Absolute Error:   {mae:>10.2f}%")
    print("="*35)'''

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from sklearn.model_selection import train_test_split

class LinearRegression:
    def __init__(self, learning_rate=0.01, n_iters=10000):
        self.lr = learning_rate
        self.n_iters = n_iters
        self.weights = None
        self.bias = None

    def fit(self, X, y):
        n_samples, n_features = X.shape
        self.weights = np.zeros(n_features)
        self.bias = 0

        for _ in range(self.n_iters):
            y_pred = np.dot(X, self.weights) + self.bias
            # Gradients
            dw = (1 / n_samples) * np.dot(X.T, (y_pred - y))
            db = (1 / n_samples) * np.sum(y_pred - y)
            
            # Update weights
            self.weights -= self.lr * dw
            self.bias -= self.lr * db

    def predict(self, X):
        return np.dot(X, self.weights) + self.bias


if __name__ == "__main__":
    df = pd.read_csv('StudentPerformance.csv')
    df = df.drop(df[df['Hours_Studied'] > 35].index, axis=0)
    df = df.drop(df[df['Hours_Studied'] <5].index, axis=0)
    df['Tutoring_Sessions'] = df['Tutoring_Sessions'].clip(upper=3)
    df['Parental_Involvement'] = df['Parental_Involvement'].map({
    'Low': 0,
    'Medium': 1,
    'High': 2
})
    df['Motivation_Level'] = df['Motivation_Level'].map({
    'Low': 0,
    'Medium': 1,
    'High': 2
})
    df['Teacher_Quality'] = df['Teacher_Quality'].map({
    'Low': 0,
    'Medium': 1,
    'High': 2
})
    teacher_median = df['Teacher_Quality'].median()
    df['Teacher_Quality'] = df['Teacher_Quality'].fillna(int(teacher_median))
    df['Teacher_Quality'] = df['Teacher_Quality'].astype(int)


    df = df.rename(columns={
    'Exam_Score':'Percentage'
})
    
    # EXPLICIT FEATURE ORDER:
    # 0: Hours_Studied
    # 1: Attendance
    # 2: Parental_Involvement
    # 3: Previous_Scores
    # 4: Motivation_Level
    # 5: Tutoring_Sessions
    # 6: Teacher_Quality
    features = ["Hours_Studied", "Attendance", "Parental_Involvement", "Previous_Scores", "Motivation_Level", "Tutoring_Sessions", "Teacher_Quality"]
    X = df[features].values / 100.0
    y = df["Percentage"].values

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    sl = MinMaxScaler()
    xtrain_scaled = sl.fit_transform(X_train)
    xtest_scaled = sl.transform(X_test)

    # Save scaler for use in app
    

    regressor = LinearRegression(learning_rate=0.01, n_iters=10000)
    regressor.fit(xtrain_scaled, y_train)
    
    predictions = regressor.predict(xtest_scaled)
    

    
    print(f"Intercept (b): {regressor.bias}")
    print(f"Coefficients (Weights): {regressor.weights}")
    

    # 2. Calculate the Mean of actual y values
    y_mean = np.mean(y_test)

    # 3. Calculate Sum of Squares Residual (Error)
    ss_res = np.sum((y_test - predictions) ** 2)

    # 4. Calculate Total Sum of Squares (Variance)
    ss_tot = np.sum((y_test - y_mean) ** 2)

    # 5. Calculate R-squared Score
    r2_score = 1 - (ss_res / ss_tot)
    
    # 6. Calculate Mean Absolute Error (MAE)
    mae = np.mean(np.abs(y_test - predictions))

    # Print Results
    print("\n" + "="*35)
    print("      MODEL PERFORMANCE REPORT")
    print("="*35)
    print(f"Residual Sum (SS_res): {ss_res:>10.2f}")
    print(f"Total Sum (SS_tot):    {ss_tot:>10.2f}")
    print("-" * 35)
    print(f"Manual R2 Score:       {r2_score:>10.4f}")
    print(f"Mean Absolute Error:   {mae:>10.2f}%")
    print("="*35)