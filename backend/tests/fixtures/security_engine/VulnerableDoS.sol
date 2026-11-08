// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableDoS {
    address[] public payees;
    uint256[] public dynamicRecords;

    // POSITIVE: Push-payment DoS inside a loop
    function distributeFunds() external {
        for (uint i = 0; i < payees.length; i++) {
            payable(payees[i]).transfer(1 ether);
        }
    }

    // POSITIVE: Unbounded loop over dynamic array length
    function processAllRecords() external view returns (uint256 sum) {
        for (uint i = 0; i < dynamicRecords.length; i++) {
            sum += dynamicRecords[i];
        }
    }
}
