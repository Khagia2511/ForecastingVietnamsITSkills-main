import json

with open('models/outputs/predictions.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print('Keys:', list(data.keys()))

sp = data.get('salary_predictions', {})
print('Salary keys:', list(sp.keys()) if sp else 'EMPTY')

if sp:
    print('\nmetrics:', sp.get('metrics'))
    
    print('\npredictions sample:')
    preds = sp.get('predictions', [])
    for item in preds[:10]:
        print(f'  {item}')
