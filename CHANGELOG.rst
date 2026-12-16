===================================
Cisco Nxos Collection Release Notes
===================================

.. contents:: Topics

v14.1.0
=======

Minor Changes
-------------

- nxos_features - new resource module to manage device features.
- nxos_interfaces - add the ``medium`` and ``port_type`` options.
- nxos_l3_interfaces - add the ``unnumbered`` option.
- nxos_ptp_global - new resource module to manage the global PTP configuration.
- nxos_ptp_interfaces - new resource module to manage the PTP configuration of interfaces.

Bugfixes
--------

- Add missing NX-OS action plugin aliases for BGP templates and FC interfaces, and use the shared action plugin for the EVPN VNIs and NVE interface aliases.
- Update nxos/config/vpc/vpc.py with the already existing `_edit_config_until_ready` call due to intermittent failures of it while using NXAPI in integration runs
- nxos_interfaces - fix ``enabled`` being lost when the interface changes between L2 and L3 in the same task, the admin state command is now sent after the mode command.
- nxos_interfaces - fix ``enabled`` sending ``shutdown`` or ``no shutdown`` on every run for an interface that is already in the wanted state but has no such line in the running config.
- nxos_interfaces - fix state ``overridden`` sending ``shutdown`` on every run for unlisted interfaces that are already shut.
- nxos_l3_interfaces - fix loopbacks reporting a change on every run for ``redirects`` and ``ipv6_redirects``, which the device does not store on loopbacks.
- nxos_l3_interfaces - normalize interface names.

New Modules
-----------

- nxos_features - Features resource module.
- nxos_ptp_global - PTP global resource module.
- nxos_ptp_interfaces - PTP interfaces resource module.

v14.0.0
=======

Release Summary
---------------

This is a major release of the ``cisco.nxos`` collection.
This changelog contains all changes to the modules and plugins in this collection
that have been made after the previous release.

Minor Changes
-------------

- nxos_evpn_vnis - new resource module to manage the Layer 2 VNIs under the ``evpn`` section with ``route_distinguisher`` and route targets. The existing ``nxos_evpn_vni`` module is unchanged.
- nxos_facts - add ``igmp_snooping`` to the resources of ``gather_network_resources``.
- nxos_interfaces - Add ``negotiate_auto`` boolean attribute to control auto-negotiation on Ethernet interfaces. Set to ``false`` to configure ``no negotiate auto`` and disable auto-negotiation; set to ``true`` to configure ``negotiate auto`` and re-enable it.
- nxos_l2_interfaces - add ``spanning_tree`` and ``storm_control`` options for the spanning-tree and storm-control settings of switchports and port-channels.
- nxos_nve_interface - new resource module to manage the ``interface nve1`` VXLAN overlay interface, including per-VNI ``suppress-arp``, ``multisite ingress-replication``, ``ingress-replication protocol bgp`` and ``mcast-group`` (contributed by Jørn Ivar Holland, originally proposed in PR 1003).
- nxos_snmp_server - Add LLDP, HSRP, and global EIGRP SNMP trap support.
- nxos_vlans - Add the ``nve_overlay`` option to manage ``system vlan nve-overlay id <vlan_id>`` per VLAN. The facts also gather ``show running-config | include nve-overlay``, and ``running_config`` for state ``parsed`` accepts its output as an optional third block.
- nxos_vlans - Fail with a clear message when the same ``vlan_id`` is listed more than once in ``config``, instead of silently ignoring the later entry.
- nxos_vrf_address_family - add ``both`` and ``evpn`` to ``route_target`` to manage ``route-target both auto evpn`` and ``route-target import|export <value> evpn`` lines.

Breaking Changes / Porting Guide
--------------------------------

- nxos_igmp_snooping - rewrite as a resource module with the states ``merged``, ``replaced``, ``overridden``, ``deleted``, ``gathered``, ``rendered`` and ``parsed``. The flat parameters and the ``present`` and ``default`` states are removed, settings are now given in ``config``, and the module also manages the per-VLAN ``vlan configuration`` blocks and the global ``vxlan``, ``proxy`` and timer settings. Migration - ``snooping`` becomes ``config.snooping``, ``group_timeout`` becomes ``config.group_timeout``, ``link_local_grp_supp`` becomes ``config.link_local_groups_suppression``, ``report_supp`` becomes ``config.report_suppression``, ``v3_report_supp`` becomes ``config.v3_report_suppression``, ``state=present`` becomes ``state=merged`` and ``state=default`` becomes ``state=deleted``. ``group_timeout`` no longer accepts ``default``, remove it with ``deleted``, ``replaced`` or ``overridden``. Update playbooks from ``snooping: false`` to ``config: {snooping: false}``.
- nxos_vpc - passing ``default`` as the value of a numeric option is no longer supported. Omit the option under ``state: replaced`` or ``state: overridden`` to reset it to the platform default.
- nxos_vpc - rewrite as a modern resource module using the ``rm_base`` pattern with all 7 states (``merged``, ``replaced``, ``overridden``, ``deleted``, ``gathered``, ``rendered``, ``parsed``). The flat top-level parameters (``domain``, ``role_priority``, ``system_priority``, ``pkl_dest``, ``pkl_src``, ``pkl_vrf``, ``peer_gw``, ``peer_sw``, ``auto_recovery``, ``delay_restore``) are replaced by a ``config`` dict. Update playbooks from ``domain: 100`` to ``config: {domain: "100", ...}``. Includes NX-OS-specific handling for ``peer-gateway``, ``peer-switch``, and composite ``peer-keepalive`` commands.
- nxos_vpc - the ``state: present`` and ``state: absent`` values are no longer accepted. Use ``state: merged`` and ``state: deleted`` instead.
- nxos_vpc_interface - rewrite as a modern resource module using the ``rm_base`` pattern with all 7 states (``merged``, ``replaced``, ``overridden``, ``deleted``, ``gathered``, ``rendered``, ``parsed``). The flat ``portchannel`` / ``vpc`` / ``peer_link`` parameters are replaced by a ``config`` list where each entry uses ``name: port-channel10`` (full interface name) as the identifier. Adds ``orphan_port_suspend`` support (``vpc orphan-port suspend``) for any interface type including Ethernet. Update playbooks from ``portchannel: 10`` to ``config: [{name: port-channel10, ...}]``. Setting ``peer_link`` or ``orphan_port_suspend`` to ``false`` now removes the corresponding line under every state, including ``merged``, and supplying both ``vpc`` and ``peer_link`` in the same ``config`` entry now fails the task instead of silently dropping ``peer_link``.

Bugfixes
--------

- nxos_interfaces - fix SVIs in their default shutdown state being reported as ``enabled: true``, since NX-OS omits the admin state from the running configuration unless the SVI has been explicitly brought up.
- nxos_interfaces - fix loopback interfaces always reporting ``changed`` when ``enabled: true`` is set, since NX-OS omits ``no shutdown`` from the running configuration for loopbacks that are in their default always-up state.
- nxos_interfaces - fix mgmt0 and port-channel interfaces always reporting ``changed`` when ``enabled: true`` is set, since NX-OS omits ``no shutdown`` from the running configuration for these interfaces in their default admin-up state, the same as for loopbacks.
- nxos_snmp_server - stop sending leftover ``use-ipv4acl`` / ``use-ipv6acl`` removals after ``no snmp-server user NAME`` already deleted the user (AAP-99708).
- nxos_vlans - Do not send ``no name`` for VLAN 1 with states replaced and overridden, NX-OS rejects a change of the name of the default VLAN.
- nxos_vlans - Fix facts missing ``mapped_vni`` for a VLAN whose configuration contains only ``vn-segment``, which made merged and replaced report a change on every run.
- nxos_vrf_address_family - Fix state ``purged`` sending only ``vrf context <name>`` and removing nothing when a VRF is listed without address families; it now removes the address families the device has for the VRF.
- nxos_vrf_global - Fix state ``purged`` sending ``no vrf context <name>`` for a VRF that does not exist on the device, which failed the task on the device instead of reporting no change. A warning lists the skipped VRFs and the documentation of ``state`` now describes ``purged``.

Documentation Changes
---------------------

- Render the shared notes of the module documentation correctly on GitHub and Galaxy, and point the connection notes to the NXOS platform guide.
- Use the same wording for the short description of the resource modules and shorten the notes of nxos_igmp_snooping.

New Modules
-----------

- nxos_evpn_vnis - EVPN VNIs resource module.
- nxos_nve_interface - NVE interface resource module.

v13.0.0
=======

Release Summary
---------------

This is a major release of the ``cisco.nxos`` collection.
This changelog contains all changes to the modules and plugins in this collection
that have been made after the previous release.

Minor Changes
-------------

- nxos_hsrp_interfaces - Adds an additional parameter called ``hold_msec`` to separately support hold interval values in milliseconds

Breaking Changes / Porting Guide
--------------------------------

- nxos_route_maps - ``match.metric`` elements changed from a list of integers to a list of dictionaries with required ``value`` and optional ``deviation`` (for NX-OS ``match metric <value> +- <deviation>``). Update playbooks from ``metric: [10, 200]`` to ``metric: [{value: 10}, {value: 200}]`` (or add ``deviation`` when needed). Fixes fact-gathering failures on that CLI.

Bugfixes
--------

- nxos_bgp_address_family - fix ``_flatten_config`` to correctly track VRF/neighbor/template context when flattening address-family lines (fixes ACA-6752, https://github.com/ansible-collections/cisco.nxos/issues/1082).
- nxos_interfaces - Send an explicit ``switchport`` (or ``no switchport``) command when creating an interface that is absent from gathered facts, instead of treating the platform ``system default switchport`` value as already applied. This allows subsequent ``nxos_l2_interfaces`` tasks to succeed on newly created Layer 2 interfaces.
- nxos_l2_interfaces - Fix ``state=merged`` to use SET instead of ADD when restricting trunk VLANs on interfaces with implicit default allowed VLANs (1-4094). Previously, merged was a no-op on default trunks because ADD against the synthesized full range added nothing. Adds ``allowed_vlans_implicit`` marker in facts to distinguish synthesized defaults from explicit configuration. ``replaced``/``overridden`` semantics are unchanged (https://github.com/ansible-collections/cisco.nxos/issues/AAP-85469).
- nxos_l3_interfaces - fix spacing in DHCP relay source-interface commands so interface type and ID are concatenated without a space (fixes ACA-6753, https://github.com/ansible-collections/cisco.nxos/issues/1059).
- nxos_snmp_server - Emit each community attribute as its own CLI command so NX-API does not reject multi-line community configuration.
- nxos_snmp_server - Emit only configured community attribute lines so empty ``snmp-server community`` commands no longer reset access to read-only.
- nxos_snmp_server - Fix community removal on replaced, overridden, and deleted states by adding a remval template so deletes emit a single ``no snmp-server community`` command instead of re-adding the community.
- nxos_snmp_server - Merge multi-line SNMP community configuration into one object per community name so group and ACL attributes round-trip correctly.
- nxos_snmp_server - Parse ``ro`` and ``rw`` community access flags from device configuration.
- nxos_snmp_server - Re-enable network_cli and NX-API integration tests, including the deleted state.
- nxos_snmp_server - Recreate a community (delete then set) when replaced or overridden changes attributes on an existing community name, so ``no snmp-server community NAME`` cannot wipe the just-applied config.
- nxos_snmp_server - parse NX-OS 10.4(4)+ ``priv des`` SNMPv3 user lines (AAP-89723). DES remains the implicit default privacy type (``aes_128`` false). The module does not render ``priv des`` back to the device.
- nxos_snmp_server - stop deleting an SNMPv3 user when ``state: replaced`` updates that user (AAP-90154).

v12.1.0
=======

Minor Changes
-------------

- Add significant number of testcases across multiple modules that were not covered due to which sonar coverage failures were being caused
- All legacy modules - add ``emit_warnings()`` call from ``ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils`` before ``module.exit_json()`` to pop and emit the ``warnings`` key via ``module.warn()``, suppressing the deprecation warning raised by ansible-core 2.23+.
- All legacy modules that already imported from ``ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils`` - extend the existing import block to include ``emit_warnings``.
- The following files - ``plugins/cliconf/nxos.py``, ``plugins/httpapi/nxos.py``, ``plugins/module_utils/network/nxos/nxos.py``, ``plugins/module_utils/network/nxos/facts/snmp_server/snmp_server.py`` - replace deprecated ``ansible.module_utils._text`` and ``ansible.module_utils.common._collections_compat`` imports with their modern equivalents (``ansible.module_utils.common.text.converters`` and ``collections.abc``).
- nxos_hsrp_interfaces - In ``replaced`` and ``overridden`` states, negate removed sub-options for ``preempt`` before applying the desired configuration. This aligns command generation with NX-OS additive CLI behavior when only part of a preempt delay setting is specified.

Bugfixes
--------

- Fix nxos_nxapi integration test assertions to use boolean conditions compatible with ansible-core 2.19+.
- Fix nxos_static_routes rtt integration test assert missing `in result.commands` for ansible-core 2.19+.
- Fix nxos_telemetry integration test asserts to use boolean Jinja expressions without template delimiters for ansible-core 2.19+.
- Fix nxos_user auth integration test assert for results.failed.
- Fix nxos_user basic integration test weak-password warnings assertions to be conditional on warnings presence for ansible-core 2.21+.
- nxos_facts - fix KeyError when show interface text output has admin preamble before the first interface on multi-module chassis (https://github.com/ansible-collections/cisco.nxos/pull/1076).
- nxos_hsrp_interfaces - Update ``preempt`` and ``priority`` templates to render optional sub-options independently, enabling per-key command generation.
- nxos_l2_interfaces - Fix replaced and overridden states for trunk allowed VLANs to set the full desired VLAN list instead of incremental add/remove.
- nxos_lag_interfaces - fix ``'NoneType' object is not iterable`` when using replaced state on a port-channel with no members (https://github.com/ansible-collections/cisco.nxos/issues/819).

v12.0.0
=======

Release Summary
---------------

This is a major release of the ``cisco.nxos`` collection.
This changelog contains all changes to the modules and plugins in this collection
that have been made after the previous release.

Breaking Changes / Porting Guide
--------------------------------

- nxos_l2_interfaces - Port-channel member interfaces are now excluded from gathered, parsed, and overridden/deleted states. Attempting to configure L2 settings directly on a port-channel member via merged, replaced, or deleted (with explicit config) states will now raise an error. Apply L2 configuration on the port-channel interface instead.

Bugfixes
--------

- nxos_bgp_global - Generate ``no bfd``, ``no bfd singlehop``, and ``no bfd multihop`` when ``bfd.set``, ``bfd.singlehop``, or ``bfd.multihop.set`` is false for BGP neighbors (https://github.com/ansible-collections/cisco.nxos/pull/1073).
- nxos_bgp_global - Update nxos_bgp_global to add prefix to `template peer*` sections as to avoid issues during facts gathering. BGP related templates are handled in nxos_bgp_template module.
- nxos_l2_interfaces - Skip port-channel member interfaces during facts gathering and command generation. Member interfaces inherit L2 config from the port-channel and cannot be configured directly.

v11.2.0
=======

Minor Changes
-------------

- Added ``content`` parameter to support pre-rendered template configurations in nxos_config module
- Updated ansible.netcommon dependency minimum required version from >=8.1.0 to >=8.5.1.
- Updated ansible.netcommon dependency minimum required version from >=8.5.1 to >=8.5.2.
- nxos_l2_interfaces - Add `trunk.allowed_vlans_none` option to explicitly configure `switchport trunk allowed vlan none` on interfaces.
- which provides a cleaner alternative to the deprecated template auto-processing behavior of the ``src`` parameter.

Deprecated Features
-------------------

- The ``src`` parameter's automatic Jinja2 template processing is deprecated and will be removed in March 2028 from nxos_config module
- Use the ``content`` parameter with ``ansible.builtin.template`` lookup instead.

Bugfixes
--------

- action plugins - Remove orphaned legacy action plugins ``acl_interface.py acl.py bgp_af.py``, ``bgp_neighbor_af.py bgp_neighbor.py bgp.py interface.py l2_interface.py l3_interface.py``, ``linkagg.py lldp.py logging.py ntp_auth.py ntp_options.py ntp.py ospf_vrf.py smu.py``, ``snmp_community.py snmp_contact.py snmp_host.py snmp_location.py snmp_traps.py snmp_user.py``, ``static_route.py vlan.py ospf.py`` that had no corresponding module.
- action plugins - Rename multiple resource module action plugins to use the ``nxos_`` prefix to match their module names and fix ``action-plugin-docs`` sanity failures blocking Automation Hub certification.
- meta/runtime.yml - Add ``plugin_routing.action`` redirects for all short-name aliases so alias-based invocations continue to resolve the renamed action plugins.
- nxos_l2_interfaces - Fix VLAN range sorting to use numeric order instead of lexicographic string sorting, which caused incorrect range generation (e.g., "1,10,100,11" instead of "1-100").
- nxos_l2_interfaces - Fix default allowed VLANs handling - trunk interfaces now correctly assume 1-4094 as default when no explicit allowed_vlans is configured.
- nxos_l2_interfaces - Fix state handling logic for merged, replaced, overridden, and deleted states to correctly add/remove VLANs based on the desired state.
- nxos_l2_interfaces - Fix to facts parsing when multiple vlan add lines are sent/parsed. These lines are now instead merged into a single command first via _flatten_vlan function, and then sent as data to be parsed
- nxos_static_routes - Fixed incorrect deletion of route in VRF even when VRF is not specified.
- plugins/action/nxos.py - Remove unused ``warnings`` list and unreachable dead code block that never executed due to ``warnings`` always being empty.

Documentation Changes
---------------------

- nxos_interfaces - Added prerequisite note that ``system default switchport shutdown`` must not be enabled on the device for the module to function correctly.

v11.1.3
=======

Bugfixes
--------

- cisco.nxos.nxos_facts - Fix AttributeError when interface has multiple IPv6 addrs and handle ROW_addr as list.

v11.1.2
=======

Bugfixes
--------

- Fixed nxos_facts module so it can handle VLAN interface facts without any issue even if addr is not defined
- Fixed nxos_static_routes module so to handle replaced and overridden state with vrf configuration.

v11.1.1
=======

Bugfixes
--------

- cisco.nxos.nxos_hsrp_intefaces - Considers version 1 as default if configuration does not specify version.
- cisco.nxos.nxos_hsrp_intefaces - Corrects idempotency issue when version is not specified in configuration.

v11.1.0
=======

Minor Changes
-------------

- Added alias for mode option as switchport_mode for nxos_l2_interfaces

Bugfixes
--------

- cisco.nxos.nxos_facts - Fix handling of facts for httapi type connection.
- cisco.nxos.nxos_hsrp_interfaces - Fix parsers for preempt and priority
- cisco.nxos.nxos_l2_interfaces - Fix cdp_enable config parsing.
- cisco.nxos.nxos_l3_interfaces - Improved the code logic for handling redirects.
- cisco.nxos.nxos_snmp_server - fixed communities parsing issue
- cisco.nxos.nxos_static_routes - Fix facts parser to filter inline VRF routes from global route collection preventing incorrect VRF route deletion.

Documentation Changes
---------------------

- Update support statement for the collection in README.md for MDS switches.

v11.0.0
=======

Release Summary
---------------

With this release, the minimum required version of `ansible.netcommon` for this collection is `>=8.1.0`. The last version known to be compatible with `ansible-core<=2.18.x` is ansible.netcommon `v8.0.1` and cisco.nxos `v10.2.0`.

Major Changes
-------------

- Bumping `dependencies` of ansible.netcommon to `>=8.1.0`, since previous versions of the dependency had compatibility issues with `ansible-core>=2.19`.

Minor Changes
-------------

- cisco.nxos.nxos_l3_interfaces - Rewrite of l3_interfaces with bug fixes and enhancements.

Bugfixes
--------

- cisco.nxos.nxos_vrf_global - Added support for rd attribute for nxos_vrf_global module.

v10.2.0
=======

Minor Changes
-------------

- nxos_interfaces - Added service-policy, logging, mac-address and snmp configuration options for interface.
- nxos_l2_interfaces - Enhances capability of the module to deal with addition attributes under l2 interfaces. Adds support for CDP, Link flap and beacon.

Bugfixes
--------

- nxos_acls - Fix issue where Not sufficient TCAM bank error not being captured by error regex.

v10.1.0
=======

Minor Changes
-------------

- hsrp_interfaces - Fixes and enhances capability of the module to deal with entire hsrp configuration under interfaces.

Deprecated Features
-------------------

- nxos_hsrp - deprecate nxos.nxos.nxos_hsrp in favor of nxos.nxos.nxos_hsrp_interfaces.
- nxos_vrf_interface - deprecate nxos.nxos.nxos_vrf_interface in favor of nxos.nxos.nxos_vrf_interfaces.

v10.0.0
=======

Release Summary
---------------

With this release, the minimum required version of `ansible-core` for this collection is `2.16.0`. The last version known to be compatible with `ansible-core` versions below `2.16` is v5.1.2.

Major Changes
-------------

- Bumping `requires_ansible` to `>=2.16.0`, since previous ansible-core versions are EoL now.

Removed Features (previously deprecated)
----------------------------------------

- This release removes all deprecated plugins that have reached their end-of-life, including:
- nxos_snmp_community
- nxos_snmp_contact
- nxos_snmp_host
- nxos_snmp_location
- nxos_snmp_user

v9.4.0
======

Minor Changes
-------------

- nxos_vpc - Added support for peer-switch feature configuration.

Bugfixes
--------

- nxos_facts - Fixes an issue in nxos_facts where IPv6 addresses within VRF contexts were not being collected in `net_all_ipv6_addresses`.
- nxos_user - fixes wrong command being generated for purge function
- nxos_vpc - fixes failure due to kickstart_ver_str not being present

v9.3.0
======

Minor Changes
-------------

- Add support for VRF address family via `vrf_address_family` resource module.
- Added nxos_vrf_interfaces resource module, that helps with configuration of vrfs within interface in favor of nxos_vrf_interface module.
- nxos_telemetry - Added support for 'overridden' state to provide complete configuration override capabilities.

Bugfixes
--------

- Fixed hardware fact gathering failure for CPU utilization parsing on NX-OS 9.3(3) by handling both list and single value formats of onemin_percent
- Fixed the invalid feature name error for port-security by updating the feature mapping from `eth_port_sec` to `eth-port-sec`.
- Fixes mixed usage of f-string and format string in action plugin for consistency.
- Fixes nxos_user purge deleting non-local users,ensuring only local users are removed.
- [bgp_templates] - fix the show commands used to ensure task does not fail if BGP is not enabled on the device.
- lag_interfaces - Fix bug where lag interfaces was not erroring on command failure. (https://github.com/ansible-collections/cisco.nxos/pull/923)
- nxos_l2_interfaces - Fixed handling of 'none' value in allowed_vlans to properly set trunk VLAN none

New Modules
-----------

- nxos_vrf_address_family - Resource module to configure VRF address family definitions.

v9.2.1
======

Bugfixes
--------

- acls - Fix lookup of range port conversion from int to string to allow strings (https://github.com/ansible-collections/cisco.nxos/pull/888).
- facts - Fixes issue where the LLDP neighbor information returns an error when empty.

Documentation Changes
---------------------

- Includes a new support related section in the README.

v9.2.0
======

Minor Changes
-------------

- nxos_bgp_global - Deprecate local_as with local_as_config which supports more configuration attributes, under neighbor.

Documentation Changes
---------------------

- nxos_bgp_global - Marks local_as under neighbor deprecated, and some documentation corrections.

v9.1.0
======

Minor Changes
-------------

- Add nxos_vrf_global resource module in favor of nxos_vrf module (https://github.com/ansible-collections/cisco.nxos/pull/870).

Bugfixes
--------

- nxos_snmp_server - correctly render entity traps (https://github.com/ansible-collections/cisco.nxos/issues/820).

v9.0.0
======

Release Summary
---------------

Starting from this release, the minimum `ansible-core` version this collection requires is `2.15.0`. The last known version compatible with ansible-core<2.15 is v8.1.0.

Major Changes
-------------

- Bumping `requires_ansible` to `>=2.15.0`, since previous ansible-core versions are EoL now.

v8.1.0
======

Minor Changes
-------------

- route_maps - support simple route-maps that do not contain set or match statements. it allows for the creation and management of purely basic route-map entries like 'route-map test-1 permit 10'.

Bugfixes
--------

- nxos_l3_interfaces - fail if encapsulation exists on a different sub-interface.
- nxos_static_routes - correctly generate command when track parameter is specified.

v8.0.0
======

Major Changes
-------------

- Updated the minimum required ansible.netcommon version to 6.1.0 to support the cli_restore module.

Minor Changes
-------------

- Add support for cli_restore functionality.
- Please refer the PR to know more about core changes (https://github.com/ansible-collections/ansible.netcommon/pull/618). The cli_restore module is a part of ansible.netcommon.

Bugfixes
--------

- nxos_facts - correct parse JSON output when multiple interfaces have IPv6 address assigned (https://github.com/ansible-collections/cisco.nxos/issues/771).

v7.0.0
======

Major Changes
-------------

- This release removes four previously deprecated modules from this collection. Please refer to the **Removed Features** section for details.

Removed Features (previously deprecated)
----------------------------------------

- The nxos_logging module has been removed with this release.
- The nxos_ntp module has been removed with this release.
- The nxos_ntp_auth module has been removed with this release.
- The nxos_ntp_options module has been removed with this release.

v6.0.3
======

Bugfixes
--------

- nxos_acls - Fix parsing of ace entries with range in it. (https://github.com/ansible-collections/cisco.nxos/issues/788)

v6.0.2
======

Bugfixes
--------

- nxos_interfaces - Correctly enable L3 interfaces on supported N3K platforms (https://github.com/ansible-collections/cisco.nxos/issues/749).

v6.0.1
======

Bugfixes
--------

- Prevents module_defaults from were being incorrectly applied to the platform action, instead of the concerned module.
- nxos_file_copy - correctly set file_pull_timeout/persistent_command_timeout value.

v6.0.0
======

Release Summary
---------------

Starting from this release, the minimum `ansible-core` version this collection requires is `2.14.0`. The last known version compatible with ansible-core<2.14 is `v5.3.0`.

Major Changes
-------------

- Bumping `requires_ansible` to `>=2.14.0`, since previous ansible-core versions are EoL now.

v5.3.0
======

Minor Changes
-------------

- nxos_config - Relax restrictions on I(src) parameter so it can be used more like I(lines). (https://github.com/ansible-collections/cisco.nxos/issues/89).

v5.2.1
======

Bugfixes
--------

- nxos_acls - fix parsing of ACE with named source/dest port range (https://github.com/ansible-collections/cisco.nxos/issues/763).
- vtp_version - allow VTP version 3 to be configured (https://github.com/ansible-collections/cisco.nxos/issues/704).

Documentation Changes
---------------------

- nxos_acls - update examples and use YAML output in them for better readibility.

v5.2.0
======

Minor Changes
-------------

- Added new module fc_interfaces
- bgp_global - support remote-as as a route-map (https://github.com/ansible-collections/cisco.nxos/issues/741).
- bgp_neighbor_address_family - support rewrite-rt-asn for ipv4 mvpn (https://github.com/ansible-collections/cisco.nxos/issues/741).
- bgp_templates - Add support for safi evpn (https://github.com/ansible-collections/cisco.nxos/issues/739).
- bgp_templates - Add support for send_community (https://github.com/ansible-collections/cisco.nxos/issues/740).
- route_maps - support extcommunity rt option (https://github.com/ansible-collections/cisco.nxos/issues/743).

Bugfixes
--------

- acls - Fix parsing error when ACE has a source port range (https://github.com/ansible-collections/cisco.nxos/issues/713).
- interfaces - Re-apply existing non-default MTU when changing mode to L2 (https://github.com/ansible-collections/cisco.nxos/issues/730).
- lag_interfaces - Allow force option to be idempotent (https://github.com/ansible-collections/cisco.nxos/issues/742).
- snmp_server - fix host delete when authentication options are present (https://github.com/ansible-collections/cisco.nxos/issues/439).

Documentation Changes
---------------------

- Update examples for bgp_address_family resource modules using yaml callback plugin.
- Update examples for bgp_global resource modules using yaml callback plugin.
- Update examples for bgp_neighbor_address_family resource modules using yaml callback plugin.
- Update examples for bgp_templates resource modules using yaml callback plugin.
- Update examples for ospf_interfaces resource modules using yaml callback plugin.
- Update examples for ospfv2 resource modules using yaml callback plugin.
- Update examples for ospfv3 resource modules using yaml callback plugin.

New Modules
-----------

- nxos_fc_interfaces - Fc Interfaces resource module

v5.1.0
======

Minor Changes
-------------

- nxos_facts - add cpu utilization data to facts.

v5.0.0
======

Major Changes
-------------

- Refer to **Removed Features** section for details.
- This release removes four of the previously deprecated modules from this collection.

Minor Changes
-------------

- Add nxos_bgp_templates module.
- nxos_user - Added dev-ops role to BUILTINS (https://github.com/ansible-collections/cisco.nxos/issues/690)

Removed Features (previously deprecated)
----------------------------------------

- The nxos_bgp module has been removed with this release.
- The nxos_bgp_af module has been removed with this release.
- The nxos_bgp_neighbor module has been removed with this release.
- The nxos_bgp_neighbor_af module has been removed with this release.

Bugfixes
--------

- nxos_static_routes - Prevent action states to generate terminal configuration command.
- nxos_static_routes - Update the delete operation of static routes to be similar to other platforms. (https://github.com/ansible-collections/cisco.nxos/issues/666)

v4.4.0
======

Minor Changes
-------------

- nxos_user - Add support for hashed passwords. (https://github.com/ansible-collections/cisco.nxos/issues/370).

Bugfixes
--------

- l3_interfaces - Append tag when updating IP address with state replaced (https://github.com/ansible-collections/cisco.nxos/issues/678).
- ntp_global - Fix incorrect handling of prefer option (https://github.com/ansible-collections/cisco.nxos/issues/670).
- nxos_banner - Add support for a custom multiline delimiter
- nxos_facts - Fix missing SVI facts (https://github.com/ansible-collections/cisco.nxos/issues/440).
- terminal - attempt privilege escalation only when prompt does not end with #

Documentation Changes
---------------------

- Fix docs of static-routes resource module.
- nxos_interfaces - Fixed module documentation and examples.
- nxos_l2_interfaces - Fixed module documentation and examples.
- nxos_l3_interfaces - Fixed module documentation and examples.

v4.3.0
======

Release Summary
---------------

Re-releasing v4.2.0 of this collection since the previously build failed to upload in Automation Hub.

v4.2.0
======

Minor Changes
-------------

- `nxos_route_maps` - add support for 'set ip next-hop <>' command in route-maps
- `nxos_vxlan_vtep` - add support for 'advertise virtual-rmac' command under nve interface

Bugfixes
--------

- `bgp` - Fix parsing remote-as for Nexus 3K (https://github.com/ansible-collections/cisco.nxos/issues/653).
- `facts` - Attempt to execute json output commands with | json-pretty first and fall back to | json if unsupported. This is a temporary workaround until https://github.com/ansible/pylibssh/issues/208 is fixed.
- `interfaces` - Correctly enable/disable VLAN interfaces (https://github.com/ansible-collections/cisco.nxos/issues/539).
- `route_maps` - resolve route-map description parameter idempotency
- `snmp_server` - fix community option to produce proper configuration with ipv4acl and ipv6acl.

v4.1.0
======

Minor Changes
-------------

- `nxos_acls` - Support ICMPv6 option. Please refer to module doc for all new options (https://github.com/ansible-collections/cisco.nxos/issues/624).
- `nxos_facts` - Update facts gathering logic to ensure that `gather_network_resources: all` does not fail for NX-OS on MDS switches.
- `nxos_l2_interfaces` - Add new mode dot1q-tunnel (https://github.com/ansible-collections/cisco.nxos/issues/600).

Bugfixes
--------

- `nxos_acls` - Fix how IPv6 prefixes are converted to hosts (https://github.com/ansible-collections/cisco.nxos/issues/623).
- `nxos_file_copy` - stop prepending redundant bootflash: to remote file names
- nxos_acls - Detect duplicate ACE error message from CLI and fail (https://github.com/ansible-collections/cisco.nxos/issues/611).
- nxos_command - Run & evaluate commands at least once even when retries is set to 0 (https://github.com/ansible-collections/cisco.nxos/issues/607).

v4.0.1
======

Bugfixes
--------

- `nxos_acls` - Parse ICMP echo-reply and echo options correctly (https://github.com/ansible-collections/cisco.nxos/issues/583).
- `nxos_acls` - Parse ICMP port-unreachable and unreachable options correctly (https://github.com/ansible-collections/cisco.nxos/issues/529).
- `nxos_acls` - Parse port-protocol options with hypenated names correctly (https://github.com/ansible-collections/cisco.nxos/issues/557).

v4.0.0
======

Major Changes
-------------

- Please use either of the following connection types - network_cli, httpapi or netconf.
- This release drops support for `connection: local` and provider dictionary.

Removed Features (previously deprecated)
----------------------------------------

- This release removes the following deprecated plugins that have reached their end-of-life.
- nxos_acl
- nxos_acl_interface
- nxos_interface
- nxos_interface_ospf
- nxos_l2_interface
- nxos_l3_interface
- nxos_linkagg
- nxos_lldp
- nxos_ospf
- nxos_ospf_vrf
- nxos_smu
- nxos_static_route
- nxos_vlan

v3.2.0
======

Minor Changes
-------------

- `nxos_l3_interfaces` - Add support for toggling ipv6 redirects (https://github.com/ansible-collections/cisco.nxos/issues/569).

Bugfixes
--------

- `nxos_telemetry` - Allow destination-group & sensor-group id to be strings.
- `nxos_telemetry` - Allow sensor-group paths to be generated without additional properties.

v3.1.2
======

Bugfixes
--------

- `nxos_facts` - Fixes parsing of module info json data when TABLE_modinfo entry is a list (https://github.com/ansible-collections/cisco.nxos/issues/559).

v3.1.1
======

Bugfixes
--------

- Fix issue with modules related to OSPF interfaces failing when the target NXOS device has subinterfaces.

v3.1.0
======

Minor Changes
-------------

- `nxos_snmp_server` - Add support for localizedV2key (https://github.com/ansible-collections/cisco.nxos/issues/415).
- `nxos_snmp_server` - Add support for sha-256 based based user authentication.

Bugfixes
--------

- `nxos_file_copy` - Skip `vrf` when running against MDS switches (https://github.com/ansible-collections/cisco.nxos/issues/508).
- `nxos_interfaces` - Enable all virtual interfaces with `enabled` set to True (https://github.com/ansible-collections/cisco.nxos/issues/335).
- `nxos_ntp_global` - Ensure idempotence for aliased keys (https://github.com/ansible-collections/cisco.nxos/issues/484).
- `nxos_snmp_server` - Fix typo for traps link cisco-xcvr-mon-status-chg.

Documentation Changes
---------------------

- Updated documentation in nxos_snmp_server, nxos_ntp_global and nxos_logging_global modules to reflect which options are unsupported on MDS switches.

v3.0.0
======

Major Changes
-------------

- The minimum required ansible.netcommon version has been bumped to v2.6.1.
- Updated base plugin references to ansible.netcommon.
- `nxos_facts` - change default gather_subset to `min` from `!config` (https://github.com/ansible-collections/cisco.nxos/issues/418).
- nxos_file_copy has been rewritten as a module. This change also removes the dependency on pexpect for file_pull operation. Since this now uses AnsibleModule class for argspec validation, the validation messages will be slighlty different. Expect changes in the return payload in some cases. All functionality remains unchanged.

Minor Changes
-------------

- `nxos_snmp_server` - add support for BGP, OSPF and OSPFv3 traps.

Bugfixes
--------

- `nxos_lag_interfaces` - Fix KeyError with state overridden when port-channel has no members (https://github.com/ansible-collections/cisco.nxos/issues/452).
- `nxos_ntp_global` - correctly propagate CLI failure for non-existent auth keys (https://github.com/ansible-collections/cisco.nxos/issues/467).
- `nxos_snmp_server` - Properly handle corner cases for snmp-server user (https://github.com/ansible-collections/cisco.nxos/issues/454).
- `snmp_server` - Snmp contact/location and location were not gathered if containing whitespaces.

v2.9.1
======

Bugfixes
--------

- Fix action plugin redirection to make module defaults work properly.
- Fix for nxos_vlans issue (https://github.com/ansible-collections/cisco.nxos/issues/425).
- `nxos_ntp_global` - Aliased `vrf` to `use_vrf` wherever applicable to maintain consistency with models for other platforms.
- nxos_snmp_server - Add alias for community (https://github.com/ansible-collections/cisco.nxos/issues/433)

Documentation Changes
---------------------

- Added notes in module docs to indicate supportability for Cisco MDS.

v2.9.0
======

Minor Changes
-------------

- Add nxos_hostname resource module.

Bugfixes
--------

- `nxos_bgp_address_family` -  Add hmm as valid option for redistribute protocol (https://github.com/ansible-collections/cisco.nxos/issues/385).
- `nxos_snmp_server` - Fix rendering context command (https://github.com/ansible-collections/cisco.nxos/issues/406).

New Modules
-----------

- nxos_hostname - Hostname resource module.

v2.8.2
======

Release Summary
---------------

The v2.8.1 of the cisco.nxos collection is not available on Ansible Automation Hub. Please download and use v2.8.2 which also contains an additional bug fix.

Bugfixes
--------

- `nxos_ntp_global` - In some cases, there is an extra whitespace in the source-interface line. This patch accounts for this behaviour in config (https://github.com/ansible-collections/cisco.nxos/issues/399).

v2.8.1
======

Bugfixes
--------

- nxos_acls - Fix incorrect parsing of remarks if it has 'ip/ipv6 access-list' in it.

v2.8.0
======

Minor Changes
-------------

- Add nxos_snmp_server resource module.

Deprecated Features
-------------------

- Deprecated nxos_snmp_community module.
- Deprecated nxos_snmp_contact module.
- Deprecated nxos_snmp_host module.
- Deprecated nxos_snmp_location module.
- Deprecated nxos_snmp_traps module.
- Deprecated nxos_snmp_user module.

New Modules
-----------

- nxos_snmp_server - SNMP Server resource module.

v2.7.1
======

Bugfixes
--------

- `nxos_acls` - Updating an existing ACE can only be done with states replaced or overridden. Using state merged will result in a failure.
- `nxos_logging_global` - Fix vlan_mgr not being gathered in facts (https://github.com/ansible-collections/cisco.nxos/issues/380).
- `nxos_vlans` - Fallback to json when json-pretty is not supported (https://github.com/ansible-collections/cisco.nxos/issues/377).

v2.7.0
======

Minor Changes
-------------

- `nxos_telemetry` - Add support for state gathered

Documentation Changes
---------------------

- Update README with information regarding MDS module testing.

v2.6.0
======

Minor Changes
-------------

- Add nxos_ntp_global module.

Deprecated Features
-------------------

- Deprecated `nxos_ntp`, `nxos_ntp_options`, `nxos_ntp_auth` modules.

Bugfixes
--------

- `nxos_acls` - Fix traceback with 'port_protocol' range (https://github.com/ansible-collections/cisco.nxos/issues/356)
- `nxos_facts` - Fix KeyError while gathering CDP neighbor facts (https://github.com/ansible-collections/cisco.nxos/issues/354).
- `nxos_ospf_interfaces` - Correctly sort interface names before rendering.
- `nxos_vlans` - switching to `| json-pretty` instead of `| json` as a workaround for the timeout issue with `libssh` (https://github.com/ansible/pylibssh/issues/208)

Documentation Changes
---------------------

- `ospf[v2, v3, _interfaces]` - Area ID should be in IP address format.

New Modules
-----------

- nxos_ntp_global - NTP Global resource module.

v2.5.1
======

Bugfixes
--------

- `nxos_facts` - Fix gathering CDP neighbor facts from certain N7Ks (https://github.com/ansible-collections/cisco.nxos/issues/329).
- `nxos_zone_zoneset` - zone member addition with smart zoning in an already existing zone should be a no-op (https://github.com/ansible-collections/cisco.nxos/issues/339).

Documentation Changes
---------------------

- Added notes in module docs to indicate supportability for Cisco MDS.

v2.5.0
======

Minor Changes
-------------

- Add nxos_logging_global resource module.

Deprecated Features
-------------------

- The nxos_logging module has been deprecated in favor of the new nxos_logging_global resource module and will be removed in a release after '2023-08-01'.

Bugfixes
--------

- Convert vlan lists to ranges in nxos_l2_interfaces (https://github.com/ansible-collections/cisco.nxos/issues/95).
- Do not expand direction 'both' into 'import' and 'export' for Nexus 9000 platforms (https://github.com/ansible-collections/cisco.nxos/issues/303).
- Prevent traceback when parsing unexpected line in nxos_static_routes.

Documentation Changes
---------------------

- Broken link in documentation fixed.

New Modules
-----------

- nxos_logging_global - Logging resource module.

v2.4.0
======

Minor Changes
-------------

- Add `advertise_l2vpn_evpn` option in `nxos_bgp_address_family` module (https://github.com/ansible-collections/cisco.nxos/issues/302).
- Add `nxos_prefix_lists` resource module.

Bugfixes
--------

- Render neighbor peer_type command correctly (https://github.com/ansible-collections/cisco.nxos/issues/308).

New Modules
-----------

- nxos_prefix_lists - Prefix-Lists resource module.

v2.3.0
======

Minor Changes
-------------

- Add `default_passive_interface` option in `nxos_ospf_interfaces`.
- Add a netconf subplugin to make netconf_* modules work with older NX-OS versions (https://github.com/ansible-collections/ansible.netcommon/issues/252).

Bugfixes
--------

- Fix how `send_community` attribute is handled in `nxos_bgp_neighbor_address_family` (https://github.com/ansible-collections/cisco.nxos/issues/281).
- Make `passive_interface` work properly when set to False.

New Plugins
-----------

Netconf
~~~~~~~

- nxos - Use nxos netconf plugin to run netconf commands on Cisco NX-OS platform.

v2.2.0
======

Minor Changes
-------------

- Add nxos_route_maps resource module.
- Add support for ansible_network_resources key allows to fetch the available resources for a platform (https://github.com/ansible-collections/cisco.nxos/issues/268).

New Modules
-----------

- nxos_route_maps - Route Maps resource module.

v2.1.1
======

Bugfixes
--------

- For versions >=2.1.0, this collection requires ansible.netcommon >=2.0.1.
- Re-releasing this collection with ansible.netcommon dependency requirements updated.

v2.1.0
======

Minor Changes
-------------

- Add support for state purged in nxos_interfaces.

Security Fixes
--------------

- Properly mask values of sensitive keys in module result.

Bugfixes
--------

- Allow commands to be properly generated with Jinja2 2.10.3 (workaround for https://github.com/pallets/jinja/issues/710).
- Allow integer values to be set for dscp key (https://github.com/ansible-collections/cisco.nxos/issues/253).
- Do not fail when parsing non rule entries in access-list config (https://github.com/ansible-collections/cisco.nxos/issues/262).

v2.0.0
======

Major Changes
-------------

- Please refer to ansible.netcommon `changelog <https://github.com/ansible-collections/ansible.netcommon/blob/main/changelogs/CHANGELOG.rst#ansible-netcommon-collection-release-notes>`_ for more details.
- Requires ansible.netcommon v2.0.0+ to support `ansible_network_single_user_mode` and `ansible_network_import_modules`.

Minor Changes
-------------

- Add bfd option for neighbors (https://github.com/ansible-collections/cisco.nxos/issues/241).
- Add hello_interval_ms option in nxos_pim_interface module to support sub-second intervals (https://github.com/ansible-collections/cisco.nxos/issues/226).
- Add nxos_bgp_address_family Resource Module.
- Add nxos_bgp_neighbor_address_family Resource Module.
- Add support df_bit and size option for nxos_ping (https://github.com/ansible-collections/cisco.nxos/pull/237).
- Adds support for `single_user_mode` command output caching.
- Move nxos_config idempotent warning message with the task response under `warnings` key if `changed` is `True`

Deprecated Features
-------------------

- Deprecated nxos_bgp_af in favour of nxos_bgp_address_family resource module.
- Deprecated nxos_bgp_neighbor_af in favour of nxos_bgp_neighbor_address_family resource module.

Bugfixes
--------

- Fail gracefully when BGP is already configured with a different ASN when states merged or replaced is used.
- Fixes to nxos_logging, nxos_igmp_snooping, nxos_l3_interfaces, nxos_ospf_interfaces and nxos_static_routes to conform with latest CLI behaviour.
- Properly configure neighbor timers and shutdown state (https://github.com/ansible-collections/cisco.nxos/issues/240).

New Modules
-----------

- nxos_bgp_address_family - BGP Address Family resource module.
- nxos_bgp_neighbor_address_family - BGP Neighbor Address Family resource module.

v1.4.0
======

Minor Changes
-------------

- Add `echo_request` option for ICMP.
- Add nxos_bgp_global resource module.

Deprecated Features
-------------------

- Deprecated `nxos_bgp` and `nxos_bgp_neighbor` modules in favor of `nxos_bgp_global` resource module.

Security Fixes
--------------

- Enable no_log for sensitive parameters in argspec.

Bugfixes
--------

- Add support for interfaces in mode 'fabricpath' to l2_interfaces (https://github.com/ansible-collections/cisco.nxos/issues/220).
- Allow enabling `fabric forwarding` feature through nxos_feature (https://github.com/ansible-collections/cisco.nxos/issues/213).
- Allow tag updates with state replaced (https://github.com/ansible-collections/cisco.nxos/issues/197).
- Fixes traceback while parsing power supply info in nxos_facts for newer NX-OS releases (https://github.com/ansible-collections/cisco.nxos/issues/192).
- Handle domain-name properly with vrf contexts (https://github.com/ansible-collections/cisco.nxos/issues/234).
- Parse interface contexts properly (https://github.com/ansible-collections/cisco.nxos/issues/195).
- Properly handle partial matches in community string (https://github.com/ansible-collections/cisco.nxos/issues/203).
- Update argspecs with default value for parameters.
- Update docs to clarify the idemptonecy releated caveat and add it in the output warnings (https://github.com/ansible-collections/ansible.netcommon/pull/189)
- config replace is actually supported for devices other than N9K and hence we should not fail, and instead let the device handle it (https://github.com/ansible-collections/cisco.nxos/issues/215).

Documentation Changes
---------------------

- Fix error in ``host_reachability`` parameter's example where a default value is used, which the ``host_reachability`` parameter does not support. Improve descriptions of some parameters to be more explicit. Correct spelling and grammar where errors were noticed.

New Modules
-----------

- nxos_bgp_global - BGP Global resource module.

v1.3.1
======

Bugfixes
--------

- Add version key to galaxy.yaml to work around ansible-galaxy bug
- Allow nxos_user to run with MDS (https://github.com/ansible-collections/cisco.nxos/issues/163).
- Fix for nxos_lag_interfaces issue (https://github.com/ansible-collections/cisco.nxos/pull/194).
- Make sure that the OSPF modules work properly when process_id is a string (https://github.com/ansible-collections/cisco.nxos/issues/198).

v1.3.0
======

Minor Changes
-------------

- Add nxos_ospf_interfaces resource module.

Deprecated Features
-------------------

- Deprecated `nxos_interface_ospf` in favor of `nxos_ospf_interfaces` Resource Module.

Bugfixes
--------

- Allow `fex-fabric` option for mode key (https://github.com/ansible-collections/cisco.nxos/issues/166).
- Fixes for nxos rpm issue (https://github.com/ansible-collections/cisco.nxos/pull/173).
- Update regex to accept the platform "N77" as supporting fabricpath.
- Vlan config diff was not removing default values

New Modules
-----------

- nxos_ospf_interfaces - OSPF Interfaces Resource Module.

v1.2.0
======

Minor Changes
-------------

- Add nxos_ospfv3 module.
- Allow other transfer protocols than scp to pull files from a NXOS device in nxos_file_copy module. sftp, http, https, tftp and ftp can be choosen as a transfer protocol, when the file_pull parameter is true..

Deprecated Features
-------------------

- Deprecated `nxos_smu` in favour of `nxos_rpm` module.
- The `nxos_ospf_vrf` module is deprecated by `nxos_ospfv2` and `nxos_ospfv3` Resource Modules.

Bugfixes
--------

- Correctly parse facts for lacp interfaces mode information (https://github.com/ansible-collections/cisco.nxos/pull/164).
- Fix for nxos smu issue (https://github.com/ansible-collections/cisco.nxos/pull/160).
- Fix regex for parsing configuration in nxos_lag_interfaces.
- Fix regexes in nxos_acl_interfaces facts and some code cleanup (https://github.com/ansible-collections/cisco.nxos/issues/149).
- Fix rendering of `log-adjacency-changes` commands.
- Preserve whitespaces in banner text (https://github.com/ansible-collections/cisco.nxos/pull/146).

New Modules
-----------

- nxos_ospfv3 - OSPFv3 resource module

v1.1.0
======

Minor Changes
-------------

- Add N9K multisite support(https://github.com/ansible-collections/cisco.nxos/pull/142)

Bugfixes
--------

- Allow facts round trip to work on nxos_vlans (https://github.com/ansible-collections/cisco.nxos/pull/141).

v1.0.2
======

Release Summary
---------------

Rereleased 1.0.1 with updated changelog.

v1.0.1
======

Minor Changes
-------------

- documentation - Use FQCN when refering to modules (https://github.com/ansible-collections/cisco.nxos/pull/116)

Bugfixes
--------

- Element type of `commands` key should be `raw` since it accepts both strings and dicts (https://github.com/ansible-collections/cisco.nxos/pull/126).
- Fix nxos_interfaces states replaced and overridden (https://github.com/ansible-collections/cisco.nxos/pull/102).
- Fixed force option in lag_interfaces.py (https://github.com/ansible-collections/cisco.nxos/pull/111).
- Make `src`, `backup` and `backup_options` in nxos_config work when module alias is used (https://github.com/ansible-collections/cisco.nxos/pull/121).
- Makes sure that docstring and argspec are in sync and removes sanity ignores (https://github.com/ansible-collections/cisco.nxos/pull/112).
- Update docs after sanity fixes to modules.
- nxos_user - do not fail when a custom role is used (https://github.com/ansible-collections/cisco.nxos/pull/130)

v1.0.0
======

New Plugins
-----------

Cliconf
~~~~~~~

- nxos - Use NX-OS cliconf to run commands on Cisco NX-OS platform

Httpapi
~~~~~~~

- nxos - Use NX-API to run commands on Cisco NX-OS platform

New Modules
-----------

- nxos_aaa_server - Manages AAA server global configuration.
- nxos_aaa_server_host - Manages AAA server host-specific configuration.
- nxos_acl - (deprecated, removed after 2022-06-01) Manages access list entries for ACLs.
- nxos_acl_interface - (deprecated, removed after 2022-06-01) Manages applying ACLs to interfaces.
- nxos_acl_interfaces - ACL interfaces resource module
- nxos_acls - ACLs resource module
- nxos_banner - Manage multiline banners on Cisco NXOS devices
- nxos_bfd_global - Bidirectional Forwarding Detection (BFD) global-level configuration
- nxos_bfd_interfaces - BFD interfaces resource module
- nxos_bgp - Manages BGP configuration.
- nxos_bgp_af - Manages BGP Address-family configuration.
- nxos_bgp_neighbor - Manages BGP neighbors configurations.
- nxos_bgp_neighbor_af - Manages BGP address-family's neighbors configuration.
- nxos_command - Run arbitrary command on Cisco NXOS devices
- nxos_config - Manage Cisco NXOS configuration sections
- nxos_evpn_global - Handles the EVPN control plane for VXLAN.
- nxos_evpn_vni - Manages Cisco EVPN VXLAN Network Identifier (VNI).
- nxos_facts - Gets facts about NX-OS switches
- nxos_feature - Manage features in NX-OS switches.
- nxos_file_copy - Copy a file to a remote NXOS device.
- nxos_gir - Trigger a graceful removal or insertion (GIR) of the switch.
- nxos_gir_profile_management - Create a maintenance-mode or normal-mode profile for GIR.
- nxos_hsrp - Manages HSRP configuration on NX-OS switches.
- nxos_hsrp_interfaces - HSRP interfaces resource module
- nxos_igmp - Manages IGMP global configuration.
- nxos_igmp_interface - Manages IGMP interface configuration.
- nxos_igmp_snooping - Manages IGMP snooping global configuration.
- nxos_install_os - Set boot options like boot, kickstart image and issu.
- nxos_interface - (deprecated, removed after 2022-06-01) Manages physical attributes of interfaces.
- nxos_interface_ospf - Manages configuration of an OSPF interface instance.
- nxos_interfaces - Interfaces resource module
- nxos_l2_interface - (deprecated, removed after 2022-06-01) Manage Layer-2 interface on Cisco NXOS devices.
- nxos_l2_interfaces - L2 interfaces resource module
- nxos_l3_interface - (deprecated, removed after 2022-06-01) Manage L3 interfaces on Cisco NXOS network devices
- nxos_l3_interfaces - L3 interfaces resource module
- nxos_lacp - LACP resource module
- nxos_lacp_interfaces - LACP interfaces resource module
- nxos_lag_interfaces - LAG interfaces resource module
- nxos_linkagg - (deprecated, removed after 2022-06-01) Manage link aggregation groups on Cisco NXOS devices.
- nxos_lldp - (deprecated, removed after 2022-06-01) Manage LLDP configuration on Cisco NXOS network devices.
- nxos_lldp_global - LLDP resource module
- nxos_lldp_interfaces - LLDP interfaces resource module
- nxos_logging - Manage logging on network devices
- nxos_ntp - Manages core NTP configuration.
- nxos_ntp_auth - Manages NTP authentication.
- nxos_ntp_options - Manages NTP options.
- nxos_nxapi - Manage NXAPI configuration on an NXOS device.
- nxos_ospf - (deprecated, removed after 2022-06-01) Manages configuration of an ospf instance.
- nxos_ospf_vrf - Manages a VRF for an OSPF router.
- nxos_ospfv2 - OSPFv2 resource module
- nxos_overlay_global - Configures anycast gateway MAC of the switch.
- nxos_pim - Manages configuration of a PIM instance.
- nxos_pim_interface - Manages PIM interface configuration.
- nxos_pim_rp_address - Manages configuration of an PIM static RP address instance.
- nxos_ping - Tests reachability using ping from Nexus switch.
- nxos_reboot - Reboot a network device.
- nxos_rollback - Set a checkpoint or rollback to a checkpoint.
- nxos_rpm - Install patch or feature rpms on Cisco NX-OS devices.
- nxos_smu - Perform SMUs on Cisco NX-OS devices.
- nxos_snapshot - Manage snapshots of the running states of selected features.
- nxos_snmp_community - Manages SNMP community configs.
- nxos_snmp_contact - Manages SNMP contact info.
- nxos_snmp_host - Manages SNMP host configuration.
- nxos_snmp_location - Manages SNMP location information.
- nxos_snmp_traps - Manages SNMP traps.
- nxos_snmp_user - Manages SNMP users for monitoring.
- nxos_static_route - (deprecated, removed after 2022-06-01) Manages static route configuration
- nxos_static_routes - Static routes resource module
- nxos_system - Manage the system attributes on Cisco NXOS devices
- nxos_telemetry - TELEMETRY resource module
- nxos_udld - Manages UDLD global configuration params.
- nxos_udld_interface - Manages UDLD interface configuration params.
- nxos_user - Manage the collection of local users on Nexus devices
- nxos_vlan - (deprecated, removed after 2022-06-01) Manages VLAN resources and attributes.
- nxos_vlans - VLANs resource module
- nxos_vpc - Manages global VPC configuration
- nxos_vpc_interface - Manages interface VPC configuration
- nxos_vrf - Manages global VRF configuration.
- nxos_vrf_af - Manages VRF AF.
- nxos_vrf_interface - Manages interface specific VRF configuration.
- nxos_vrrp - Manages VRRP configuration on NX-OS switches.
- nxos_vtp_domain - Manages VTP domain configuration.
- nxos_vtp_password - Manages VTP password configuration.
- nxos_vtp_version - Manages VTP version configuration.
- nxos_vxlan_vtep - Manages VXLAN Network Virtualization Endpoint (NVE).
- nxos_vxlan_vtep_vni - Creates a Virtual Network Identifier member (VNI)

Storage
~~~~~~~

- nxos_devicealias - Configuration of device alias.
- nxos_vsan - Configuration of vsan.
- nxos_zone_zoneset - Configuration of zone/zoneset.
