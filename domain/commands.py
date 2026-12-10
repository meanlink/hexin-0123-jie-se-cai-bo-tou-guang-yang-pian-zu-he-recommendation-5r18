"""Operations exposed to the HTTP and local CLI dispatchers."""
from domain import pane, lamp, transmission, opening, mockup

OPERATIONS = {
    'catalog-pane': (pane.create, ("admin", "operator")),
    'expire-lamp': (lamp.change, ("admin",)),
    'history-lamp': (lamp.history, ("admin", "operator")),
    'history-mockup': (mockup.history, ("admin", "operator")),
    'history-opening': (opening.history, ("admin", "operator")),
    'history-pane': (pane.history, ("admin", "operator")),
    'history-transmission': (transmission.history, ("admin", "operator")),
    'lamp-at-day': (lamp.calibration, ("admin", "operator", "viewer")),
    'list-lamp': (lamp.list_records, ("admin", "operator", "viewer")),
    'list-mockup': (mockup.list_records, ("admin", "operator", "viewer")),
    'list-opening': (opening.list_records, ("admin", "operator", "viewer")),
    'list-pane': (pane.list_records, ("admin", "operator", "viewer")),
    'list-transmission': (transmission.list_records, ("admin", "operator", "viewer")),
    'log-transmission': (transmission.create, ("admin", "operator")),
    'measure-cut-budget': (opening.budget, ("admin", "operator", "viewer")),
    'open-trial-board': (mockup.create, ("admin", "operator")),
    'pane-trim': (pane.machining, ("admin", "operator", "viewer")),
    'read-transmission': (transmission.measured, ("admin", "operator", "viewer")),
    'recommend-trial-board': (mockup.suggest, ("admin", "operator", "viewer")),
    'register-lamp': (lamp.create, ("admin", "operator")),
    'register-opening': (opening.create, ("admin", "operator")),
    'retire-pane': (pane.change, ("admin",)),
}

NO_REPLAY = ('history-lamp', 'history-mockup', 'history-opening', 'history-pane', 'history-transmission', 'lamp-at-day', 'list-lamp', 'list-mockup', 'list-opening', 'list-pane', 'list-transmission', 'measure-cut-budget', 'pane-trim', 'read-transmission', 'recommend-trial-board')
