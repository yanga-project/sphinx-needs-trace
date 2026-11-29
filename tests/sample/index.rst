Sample
======

.. traceability-totals::

.. traceability-findings::

.. trace-graph::

.. trace-graph::
   :start: Dim the light

.. req:: Control the light
   :id: R_001

.. spec:: Switch the light
   :id: S_001
   :refines: R_001

.. spec:: Dim the light
   :id: S_002
   :refines: R_001

.. impl:: Light driver
   :id: I_001
   :implements: S_001, S_002

.. test:: Light switches on
   :id: T_001
   :tests: S_001
   :results: [[links_from_filter("type == 'testcase' and classname == 'light'")]]

.. test-file:: Test results
   :file: results.xml
   :id: TESTFILE
   :auto_suites:
   :auto_cases:
