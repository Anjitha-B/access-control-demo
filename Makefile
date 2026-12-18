test:
	pytest -q

test-no-lock1:
	DISABLE_LOCK_1=true pytest -q

test-no-rls:
	RLS=off pytest -q

test-no-locks:
	DISABLE_LOCK_1=true RLS=off pytest -q

test-view-definer:
	VIEW=definer pytest -q

.PHONY: test test-no-lock1 test-no-rls test-no-locks test-view-definer
