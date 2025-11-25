import dash
from dash import dcc, html, Input, Output, callback
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')

# Инициализация приложения Dash
app = dash.Dash(__name__, title='KRI Dashboard')
server = app.server


# Генерация тестовых данных
def generate_sample_data():
    np.random.seed(42)

    # Создаем временной ряд за последние 12 месяцев
    dates = pd.date_range(start='2023-01-01', end='2023-12-31', freq='M')

    data = {
        'date': dates,
        'employee_turnover': np.random.uniform(5, 25, len(dates)),  # Текучесть кадров %
        'overdue_receivables': np.random.uniform(10, 40, len(dates)),  # Просроченная дебиторка %
        'it_incidents': np.random.randint(5, 50, len(dates)),  # Количество ИТ-инцидентов
        'compliance_breaches': np.random.randint(0, 15, len(dates)),  # Нарушения compliance
        'operational_losses': np.random.uniform(1000, 50000, len(dates))  # Операционные потери
    }

    return pd.DataFrame(data)


# Определение порогов для KRI
KRI_THRESHOLDS = {
    'employee_turnover': {
        'green': 10,
        'yellow': 15,
        'red': 20,
        'unit': '%',
        'description': 'Уровень текучести кадров'
    },
    'overdue_receivables': {
        'green': 15,
        'yellow': 25,
        'red': 35,
        'unit': '%',
        'description': 'Доля просроченной дебиторской задолженности'
    },
    'it_incidents': {
        'green': 15,
        'yellow': 25,
        'red': 35,
        'unit': 'шт.',
        'description': 'Количество ИТ-инцидентов'
    },
    'compliance_breaches': {
        'green': 3,
        'yellow': 7,
        'red': 10,
        'unit': 'шт.',
        'description': 'Нарушения требований compliance'
    },
    'operational_losses': {
        'green': 10000,
        'yellow': 25000,
        'red': 40000,
        'unit': 'руб.',
        'description': 'Операционные потери'
    }
}


def get_status_color(value, kri_name):
    """Определение цвета статуса на основе порогов"""
    thresholds = KRI_THRESHOLDS[kri_name]
    if value <= thresholds['green']:
        return 'green'
    elif value <= thresholds['yellow']:
        return 'orange'
    else:
        return 'red'


def create_gauge_chart(value, kri_name, title):
    """Создание индикаторного графика (gauge)"""
    thresholds = KRI_THRESHOLDS[kri_name]
    current_color = get_status_color(value, kri_name)

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=value,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title},
        delta={'reference': thresholds['green'], 'increasing': {'color': "red"}},
        gauge={
            'axis': {'range': [None, thresholds['red'] * 1.2]},
            'bar': {'color': current_color},
            'steps': [
                {'range': [0, thresholds['green']], 'color': 'lightgreen'},
                {'range': [thresholds['green'], thresholds['yellow']], 'color': 'lightyellow'},
                {'range': [thresholds['yellow'], thresholds['red'] * 1.2], 'color': 'lightcoral'}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': thresholds['red']
            }
        }
    ))

    fig.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=20))
    return fig


def create_trend_chart(df, kri_name, title):
    """Создание графика тренда"""
    thresholds = KRI_THRESHOLDS[kri_name]

    fig = go.Figure()

    # Добавляем зоны
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=[thresholds['green']] * len(df),
        fill=None,
        mode='lines',
        line=dict(color='green', width=0),
        showlegend=False,
        name='Зеленая зона'
    ))

    fig.add_trace(go.Scatter(
        x=df['date'],
        y=[thresholds['yellow']] * len(df),
        fill='tonexty',
        mode='lines',
        line=dict(color='yellow', width=0),
        showlegend=False,
        name='Желтая зона'
    ))

    fig.add_trace(go.Scatter(
        x=df['date'],
        y=[thresholds['red'] * 1.2] * len(df),
        fill='tonexty',
        mode='lines',
        line=dict(color='red', width=0),
        showlegend=False,
        name='Красная зона'
    ))

    # Добавляем линию данных
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df[kri_name],
        mode='lines+markers',
        name=title,
        line=dict(color='blue', width=3),
        marker=dict(size=8)
    ))

    fig.update_layout(
        title=title,
        xaxis_title='Дата',
        yaxis_title='Значение',
        height=300,
        showlegend=True
    )

    return fig


# Загрузка данных
df = generate_sample_data()

# Создание layout дашборда
app.layout = html.Div([
    html.Div([
        html.H1("📊 Дашборд Key Risk Indicators (KRI)",
                style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': 30}),

        html.Div([
            html.Div([
                html.H3("Текущее состояние рисков", style={'textAlign': 'center'}),
                html.Div(id='risk-status-cards', className='row')
            ], className='twelve columns'),
        ], className='row'),

        html.Hr(),

        # Фильтры
        html.Div([
            html.Div([
                html.Label("Выберите период:"),
                dcc.DatePickerRange(
                    id='date-picker',
                    start_date=df['date'].min(),
                    end_date=df['date'].max(),
                    display_format='YYYY-MM'
                )
            ], className='six columns'),

            html.Div([
                html.Label("Выберите KRI для детального анализа:"),
                dcc.Dropdown(
                    id='kri-selector',
                    options=[
                        {'label': KRI_THRESHOLDS[kri]['description'], 'value': kri}
                        for kri in KRI_THRESHOLDS.keys()
                    ],
                    value='employee_turnover'
                )
            ], className='six columns'),
        ], className='row', style={'marginBottom': 20}),

        # Графики
        html.Div([
            html.Div([
                dcc.Graph(id='gauge-chart')
            ], className='six columns'),

            html.Div([
                dcc.Graph(id='trend-chart')
            ], className='six columns'),
        ], className='row'),

        # Сводная таблица
        html.Div([
            html.H3("Исторические данные KRI"),
            html.Div(id='kri-table')
        ], style={'marginTop': 30}),

    ], className='container')
])


@app.callback(
    [Output('risk-status-cards', 'children'),
     Output('gauge-chart', 'figure'),
     Output('trend-chart', 'figure'),
     Output('kri-table', 'children')],
    [Input('date-picker', 'start_date'),
     Input('date-picker', 'end_date'),
     Input('kri-selector', 'value')]
)
def update_dashboard(start_date, end_date, selected_kri):
    # Фильтрация данных по дате
    filtered_df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
    latest_data = filtered_df.iloc[-1] if len(filtered_df) > 0 else df.iloc[-1]

    # Создание карточек статусов
    status_cards = []
    for kri_name, thresholds in KRI_THRESHOLDS.items():
        value = latest_data[kri_name]
        color = get_status_color(value, kri_name)
        color_map = {'green': '#2ecc71', 'orange': '#f39c12', 'red': '#e74c3c'}

        card = html.Div([
            html.Div([
                html.H4(thresholds['description']),
                html.H2(f"{value:.1f} {thresholds['unit']}",
                        style={'color': color_map[color]}),
                html.P(f"Пороги: 🟢{thresholds['green']} 🟡{thresholds['yellow']} 🔴{thresholds['red']}")
            ], className='card', style={
                'padding': '15px',
                'margin': '10px',
                'borderRadius': '5px',
                'backgroundColor': '#f8f9fa',
                'borderLeft': f'5px solid {color_map[color]}'
            })
        ], className='three columns')

        status_cards.append(card)

    # Создание графиков
    gauge_fig = create_gauge_chart(latest_data[selected_kri], selected_kri,
                                   KRI_THRESHOLDS[selected_kri]['description'])
    trend_fig = create_trend_chart(filtered_df, selected_kri,
                                   f"Тренд {KRI_THRESHOLDS[selected_kri]['description']}")

    # Создание таблицы
    table_data = filtered_df.copy()
    table_data['date'] = table_data['date'].dt.strftime('%Y-%m')

    for kri_name in KRI_THRESHOLDS.keys():
        table_data[f'{kri_name}_status'] = table_data[kri_name].apply(
            lambda x: get_status_color(x, kri_name)
        )

    table = dash.dash_table.DataTable(
        data=table_data.to_dict('records'),
        columns=[
            {'name': 'Дата', 'id': 'date'},
            *[{'name': KRI_THRESHOLDS[kri]['description'], 'id': kri}
              for kri in KRI_THRESHOLDS.keys()]
        ],
        style_cell={'textAlign': 'center'},
        style_header={'backgroundColor': '#2c3e50', 'color': 'white', 'fontWeight': 'bold'},
        style_data_conditional=[
                                   {
                                       'if': {
                                           'filter_query': f'{{{kri_name}_status}} = "green"',
                                           'column_id': kri_name
                                       },
                                       'backgroundColor': '#d4edda',
                                       'color': '#155724'
                                   } for kri_name in KRI_THRESHOLDS.keys()
                               ] + [
                                   {
                                       'if': {
                                           'filter_query': f'{{{kri_name}_status}} = "orange"',
                                           'column_id': kri_name
                                       },
                                       'backgroundColor': '#fff3cd',
                                       'color': '#856404'
                                   } for kri_name in KRI_THRESHOLDS.keys()
                               ] + [
                                   {
                                       'if': {
                                           'filter_query': f'{{{kri_name}_status}} = "red"',
                                           'column_id': kri_name
                                       },
                                       'backgroundColor': '#f8d7da',
                                       'color': '#721c24'
                                   } for kri_name in KRI_THRESHOLDS.keys()
                               ]
    )

    return status_cards, gauge_fig, trend_fig, table


# Стили CSS
app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            .card {
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                transition: all 0.3s ease;
            }
            .card:hover {
                box-shadow: 0 6px 12px rgba(0,0,0,0.15);
                transform: translateY(-2px);
            }
            body {
                font-family: Arial, sans-serif;
                background-color: #f8f9fa;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

if __name__ == '__main__':
    # ИСПРАВЛЕННАЯ СТРОКА: используем app.run() вместо app.run_server()
    app.run(debug=True, port=8050)