"""Prices of the town services a subject meets a need with (SURV-06).

A meal at the inn costs gold (SURV-06: "a meal where meals are served, for a price"). Nothing is free (owner decisions 44 and 73): under the ATOMIC payment law
(`service_admission`) a service is delivered only for the full price, taken with the service in one transfer (the debit equals what the payee receives: `conservation.service_price`).
`building_services` charges it and the admission rule reads the same value (TCK-20261023-FREE-MEAL-REMOVED-AS-ITS-OWN-STEP-BEFORE-M1).
The inn meal's price and relief are values of its service row (``data/content/world/service_rows.yaml``); the bed's price is here.
"""
REST_PRICE_GOLD = 10
