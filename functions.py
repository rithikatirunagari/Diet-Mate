import pandas as pd
import numpy as np
from sklearn.neighbors import NearestNeighbors

def calculate_BMI(weight, height):
    height_in_M = height / 100
    return weight / height_in_M ** 2

def calculate_BMR(weight, height, age, gender):
    if gender == 0:
        return 447.593 + (9.247 * weight) + (3.098 * height) - (4.330 * age)
    else:
        return 88.362 + (13.397 * weight) + (4.799 * height) - (5.677 * age)

def needed_cal(activity, BMR):
    if activity == 0:
        return BMR * 1.2
    elif activity == 1:
        return BMR * 1.375
    elif activity == 2:
        return BMR * 1.55
    elif activity == 3:
        return BMR * 1.725
    else:
        return BMR * 1.9

def calculate_calory_from_profile(profile):
    weight = float(profile.weight)
    height = float(profile.height)
    age = int(profile.age)
    gender = 0 if profile.gender and profile.gender.lower() == 'female' else 1
    activity_level = int(profile.activity_level) if profile.activity_level is not None else 0
    goal = profile.goal.lower() if profile.goal else 'maintain'

    BMI = calculate_BMI(weight, height)
    BMR = calculate_BMR(weight, height, age, gender)
    daily_calory_needed = needed_cal(activity_level, BMR)

    # Adjust calories based on goal
    if goal == 'lose':
        daily_calory_needed -= 500
        message = "Goal: Lose weight"
    elif goal == 'gain':
        daily_calory_needed += 500
        message = "Goal: Gain weight"
    else:
        message = "Goal: Maintain weight"

    # BMI message
    if BMI < 16:
        bmi_msg = "According to your BMI, you are Severely Underweight"
    elif BMI < 18.5:
        bmi_msg = "According to your BMI, you are Underweight"
    elif BMI < 25:
        bmi_msg = "According to your BMI, you are Healthy"
    elif BMI < 30:
        bmi_msg = "According to your BMI, you are Overweight"
    else:
        bmi_msg = "According to your BMI, you are Severely Overweight"

    return {
        'daily_calory': [daily_calory_needed, 100, 406, 10, 96, 11],
        'message': f"{message}. {bmi_msg}",
        "BMI": float(BMI),  # <-- Ensure this is a float
        'cal': float(daily_calory_needed)
    }

def get_nearest_neighbors(data, point, n_neighbors=4):
    # Select columns
    a = pd.concat([data.iloc[:, 5], data.iloc[:, 7:12]], axis=1)
    X = a.values
    
    # Initialize NearestNeighbors class with number of neighbors you want to find
    nn = NearestNeighbors(n_neighbors=4)
    
    # Fit the model to your data
    nn.fit(X)
    
    # Find the nearest neighbors to your point
    distances, indices = nn.kneighbors(point)
    
    return indices, distances

def recomanded_food(user_input):
    import pandas as pd
    import numpy as np

    data = pd.read_csv('food_data_1.csv')
    breakfast_data = data[data['breakfast'] == 1]
    lunch_data = data[data['lunch'] == 1]
    dinner_data = data[data[' dinner'] == 1]

    # Filter for BMI if needed
    if user_input['BMI'] > 25:
        breakfast_data = breakfast_data[breakfast_data['food_calories'] < 400]
        lunch_data = lunch_data[lunch_data['food_calories'] < 600]
        dinner_data = dinner_data[dinner_data['food_calories'] < 600]

    user_value = user_input['daily_calory']
    point = np.array(user_value).reshape(1, -1)

    # Breakfast (limit to 3)
    breakfast_indices, _ = get_nearest_neighbors(breakfast_data, point, n_neighbors=3)
    breakfast_food = []
    breakfast_ids = set()
    for i in breakfast_indices[0][:3]:
        image_path = str(data.loc[i, 'image']).replace('static/', '').replace('static\\', '').replace('\\', '/')
        breakfast_food.append([
            data.loc[i, 'food_name'],
            image_path,
            data.loc[i, 'food_calories']
    ])
        breakfast_ids.add(i)

    # Exclude breakfast foods from lunch, Lunch (limit to 3)
    lunch_data_unique = lunch_data.drop(breakfast_ids, errors='ignore')
    lunch_indices, _ = get_nearest_neighbors(lunch_data_unique, point, n_neighbors=3)
    lunch_food = []
    lunch_ids = set()
    for i in lunch_indices[0][:3]:
        image_path = str(data.loc[i, 'image']).replace('static/', '').replace('static\\', '').replace('\\', '/')
        lunch_food.append([
            data.loc[i, 'food_name'],
            image_path,
            data.loc[i, 'food_calories']
    ])
        lunch_ids.add(i)

    # Exclude breakfast and lunch foods from dinner, Dinner (limit to 3)
    dinner_data_unique = dinner_data.drop(breakfast_ids.union(lunch_ids), errors='ignore')
    dinner_indices, _ = get_nearest_neighbors(dinner_data_unique, point, n_neighbors=3)
    dinner_food = []
    for i in dinner_indices[0][:3]:
        image_path = str(data.loc[i, 'image']).replace('static/', '').replace('static\\', '').replace('\\', '/')
        dinner_food.append([
            data.loc[i, 'food_name'],
            image_path,
            data.loc[i, 'food_calories']
    ])

    return {
        'breakfast': breakfast_food,
        'lunch': lunch_food,
        'dinner': dinner_food,
        'message': user_input['message'],
        'BMI': float(user_input['BMI']),
        'cal': float(user_input['cal']),
        'breakfast_pct': int(0.3 * 100),
        'lunch_pct': int(0.4 * 100),
        'dinner_pct': int(0.3 * 100)
    }