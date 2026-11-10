// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableReentrancy {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    // POSITIVE: State modified after external call (CEI violation)
    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient");
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
        balances[msg.sender] -= amount;
    }

    // POSITIVE: Read-only reentrancy query based on transient contract balance
    function getVirtualPrice() external view returns (uint256) {
        return address(this).balance / 1e18;
    }
}
