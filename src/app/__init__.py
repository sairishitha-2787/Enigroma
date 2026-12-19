"""Interface (tasks F1 to F5, owner: Snehitha).

- data.py reads data/mock/ (F1).
- views.py holds the logic for the memory panel (F2), proposal view and approve button (F3)
  and wave chart (F4).
- streamlit_app.py lays out the pages. Neither data.py nor views.py needs Streamlit, so
  their tests run without it.

    streamlit run src/app/streamlit_app.py

The wave chart's memory agent line reads views.RESULTS_FILE (data/eval_wave3.json),
which the evaluation (E2) writes. Until then the chart shows the baseline only.
"""
