def _is_authorisation(ug) -> bool:
    return bool(ug and ug.user_group_type and ug.user_group_type.is_authorisation)


def has_authorisation_group(user_orm) -> bool:
    for eugl in user_orm.user_groups:
        if _is_authorisation(eugl.user_group):
            return True
    return False


def resolve_user_permissions(user_orm, fallback_group=None) -> frozenset[tuple[str, str]]:
    if fallback_group is not None and not has_authorisation_group(user_orm):
        return frozenset(fallback_group.permissions)

    perms: set[tuple[str, str]] = set()

    for eugl in user_orm.user_groups:
        ug = eugl.user_group
        if not _is_authorisation(ug):
            continue
        perms |= ug.permissions

    return frozenset(perms)


def resolve_user_permission_sets(user_orm, fallback_group=None) -> frozenset[tuple[str, frozenset[str]]]:
    if fallback_group is not None and not has_authorisation_group(user_orm):
        return frozenset(fallback_group.permission_sets)

    perms: set[tuple[str, frozenset[str]]] = set()

    for eugl in user_orm.user_groups:
        ug = eugl.user_group
        if not _is_authorisation(ug):
            continue
        perms |= ug.permission_sets

    return frozenset(perms)


def resolve_user_is_bypass(user_orm) -> bool:
    for eugl in user_orm.user_groups:
        ug = eugl.user_group
        if not _is_authorisation(ug):
            continue
        if ug.is_bypass:
            return True
    return False
