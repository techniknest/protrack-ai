import pandas as pd
import matplotlib.pyplot as plt

# Load your exported CSV file
data = pd.read_csv('instance/productivity_data.csv')

# Show first few rows
print(data.head())

# Convert start_time and end_time to datetime objects
data['start_time'] = pd.to_datetime(data['start_time'])
data['end_time'] = pd.to_datetime(data['end_time'])

# Plot total duration distribution
plt.hist(data['duration_minutes'], bins=10, color='skyblue', edgecolor='black')
plt.title("Task Duration Distribution")
plt.xlabel("Duration (minutes)")
plt.ylabel("Number of Tasks")
plt.show()

# Calculate some basic AI stats:
print("\nSummary:")
print("Total Tasks:", len(data))
print("Average Duration:", round(data['duration_minutes'].mean(), 2), "minutes")
print("Max Duration:", round(data['duration_minutes'].max(), 2), "minutes")
print("Min Duration:", round(data['duration_minutes'].min(), 2), "minutes")

# -----------------------------------
# AI Productivity Insights
# -----------------------------------

# Top time-consuming tasks
task_summary = data.groupby('task_title')['duration_minutes'].sum().sort_values(ascending=False)

print("\nTop Time-Consuming Tasks:")
print(task_summary)

# Visualize top 5 tasks
task_summary.head(5).plot(kind='barh', color='salmon')
plt.title("Top 5 Time-Consuming Tasks")
plt.xlabel("Total Minutes Spent")
plt.gca().invert_yaxis()
plt.show()

# AI Productivity Tip:
avg_duration = data['duration_minutes'].mean()

if avg_duration > 60:
    print("\nAI Insight: You are spending on average more than 1 hour per task. Consider splitting big tasks into smaller chunks!")
else:
    print("\nAI Insight: Great pacing! Your average task duration looks healthy.")

