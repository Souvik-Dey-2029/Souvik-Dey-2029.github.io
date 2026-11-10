// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./interfaces/IVault.sol";

contract VaultRouter {
    IVault public vault;

    constructor(address _vault) {
        vault = IVault(_vault);
    }

    function routeDeposit() external payable {
        vault.deposit{value: msg.value}();
    }

    function routeWithdraw() external {
        vault.withdraw();
    }
}

