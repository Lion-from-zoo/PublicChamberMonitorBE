REPORT_DATA_TEMPLATE = {
    "report_info": {"quarter": 1, "year": 0, "chamber": "имя"},
    "activities": {
        "items": [],
        "stats": {
            "all": {
                "amount": 0,
                "events": 0,
                "congrats": 0,
                "info": 0,
                "other": 0,
            },
            "event_types": {
                "заседание": 0,
                "форум": 0,
                "конференция": 0,
                "круглый_стол": 0,
                "слушания": 0,
                "акция": 0,
                "совещание": 0,
                "семинар": 0,
                "встреча": 0,
                "приём_граждан": 0,
                "другое": 0,
            },
        },
    },
    "members": {},
    "evaluation": {"value": 5, "reason": "гладиолус"},
    "recomandations": "Хорошо делайте, а плохо не делайте.",
}

QUARTER_TO_MONTHS = {1: [0, 2], 2: [3, 5], 3: [6, 8], 4: [9, 11]}
